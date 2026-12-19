"""HTTP client for the BujaSaju B2Agent personality & saju API.

Endpoints
    POST https://bujasaju.net/api/personality/analyze   temperament profile (deterministic fields + LLM narrative)
    POST https://bujasaju.net/api/saju/chart            four pillars chart (deterministic, no LLM)
    POST https://bujasaju.net/api/saju/newyear          new-year forecast (rule engine, deterministic)
    GET  https://bujasaju.net/api/personality/usage
    GET  https://bujasaju.net/api/personality/plans

The B2Agent positioning: AI agents and CRM receive customer temperament as JSON
from a deterministic engine. The free taste needs no card — 7 days, 35 calls in
total (5 per day; chart, newyear and analyze all count), with AI personality
analysis (analyze) limited to 2 per day and 5 in total. One free key per IP
and email (no re-issue after expiry).

Auth
    Authorization: Bearer <key>     (or X-API-Key: <key>)
    The key is read from the BUJASAJU_API_KEY environment variable.
    A key is never accepted as a tool argument, so it cannot end up in an
    agent transcript or a log line.

This module has no MCP dependency, so it can be used from plain Python,
LangChain, n8n or any other runtime.
"""

from __future__ import annotations

import os
import re
from datetime import date
from typing import Any, Mapping

import httpx

__version__ = "0.2.2"

DEFAULT_BASE_URL = "https://bujasaju.net"
ANALYZE_PATH = "/api/personality/analyze"
CHART_PATH = "/api/saju/chart"
NEWYEAR_PATH = "/api/saju/newyear"
USAGE_PATH = "/api/personality/usage"
PLANS_PATH = "/api/personality/plans"

DEFAULT_TARGET_YEAR = 2027
USER_AGENT = f"bujasaju-mcp/{__version__} (+https://bujasaju.net)"

API_KEY_ENV = "BUJASAJU_API_KEY"
BASE_URL_ENV = "BUJASAJU_BASE_URL"

#: The server answers in 3-5 s on average; 30 s is its own worst case.
DEFAULT_TIMEOUT = 60.0

FREE_KEY_URL = "https://bujasaju.net/en/api-personality.html#sandbox"
PRICING_URL = "https://bujasaju.net/en/api-personality.html#pricing"
DOCS_URL = "https://bujasaju.net/en/api-personality.html#docs"

SUPPORTED_LANGS = ("ko", "en", "ja", "zh", "es")
FREE_TIER_CALLS_PER_DAY = 5            # all free calls per day: chart, newyear, analyze
FREE_TIER_ANALYZE_PER_DAY = 2          # AI personality analysis (analyze): per day
FREE_TIER_ANALYZE_TOTAL = 5            # AI personality analysis (analyze): total over the 7 days
FREE_TIER_CALLS_PER_PERIOD = 35
FREE_TIER_DAYS = 7
FREE_TIER_IP_PER_DAY = 15

_LANG_ALIASES = {
    "ko": "ko", "kr": "ko", "korean": "ko", "한국어": "ko",
    "en": "en", "eng": "en", "english": "en",
    "ja": "ja", "jp": "ja", "japanese": "ja", "日本語": "ja",
    "zh": "zh", "cn": "zh", "zh-cn": "zh", "chinese": "zh", "中文": "zh",
    "es": "es", "spanish": "es", "español": "es",
}

_GENDER_ALIASES = {
    "male": "남", "m": "남", "man": "남", "boy": "남", "남": "남", "남성": "남", "남자": "남",
    "female": "여", "f": "여", "woman": "여", "girl": "여", "여": "여", "여성": "여", "여자": "여",
}

_CALENDAR_ALIASES = {
    "solar": "양력", "yang": "양력", "양력": "양력", "양": "양력",
    "lunar": "음력", "eum": "음력", "음력": "음력", "음": "음력",
    "lunar_leap": "음력윤달", "leap": "음력윤달", "윤달": "음력윤달", "음력윤달": "음력윤달",
}

#: (name, start hour) of the twelve two-hour pillars used by the API.
_HOUR_BUCKETS = (
    ("자시", 23), ("축시", 1), ("인시", 3), ("묘시", 5),
    ("진시", 7), ("사시", 9), ("오시", 11), ("미시", 13),
    ("신시", 15), ("유시", 17), ("술시", 19), ("해시", 21),
)
_UNKNOWN_TIME = {"", "unknown", "none", "null", "n/a", "모름", "미상", "시각모름", "시간모름"}


class BujasajuError(RuntimeError):
    """An error the API returned, or one raised before a request was made.

    ``message`` is safe to show to a user: it never contains the API key.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        code: str | None = None,
        hint: str | None = None,
    ) -> None:
        self.status = status
        self.code = code
        self.hint = hint
        self.detail = message
        super().__init__(self.__str__())

    def __str__(self) -> str:  # noqa: D105
        head = f"[{self.status} {self.code}] " if self.status or self.code else ""
        tail = f"\nHint: {self.hint}" if self.hint else ""
        return f"{head}{self.detail}{tail}"


# ---------------------------------------------------------------------------
# Input normalisation
# ---------------------------------------------------------------------------

def normalize_gender(value: str) -> str:
    """Accept ``male`` / ``female`` / ``남`` / ``여`` and return the API value."""
    key = str(value or "").strip().lower()
    if key in _GENDER_ALIASES:
        return _GENDER_ALIASES[key]
    raise ValueError(
        f"gender must be 'male' or 'female' (or 남/여); got {value!r}."
    )


def normalize_calendar(value: str | None) -> str:
    """Accept ``solar`` / ``lunar`` / ``lunar_leap`` and return the API value."""
    key = str(value or "solar").strip().lower()
    if key in _CALENDAR_ALIASES:
        return _CALENDAR_ALIASES[key]
    raise ValueError(
        f"calendar must be 'solar', 'lunar' or 'lunar_leap'; got {value!r}."
    )


def normalize_lang(value: str | None) -> str:
    """Return one of ko/en/ja/zh/es. The API default is 'ko'; this client's is 'en'."""
    key = str(value or "en").strip().lower()
    if key in _LANG_ALIASES:
        return _LANG_ALIASES[key]
    raise ValueError(
        f"lang must be one of {', '.join(SUPPORTED_LANGS)}; got {value!r}."
    )


def normalize_birth_date(value: str) -> str:
    """Accept 1990-03-15, 1990/3/15 or 1990.3.15 and return ``YYYY-MM-DD``."""
    text = str(value or "").strip()
    match = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", text)
    if not match:
        raise ValueError(f"birth_date must be YYYY-MM-DD; got {value!r}.")
    year, month, day = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError as exc:
        raise ValueError(f"birth_date is not a real date: {value!r}.") from exc


def normalize_birth_time(value: str | None) -> str | None:
    """Turn a birth time into ``HH:MM``, or ``None`` when the time is unknown.

    Accepted: ``14:30``, ``9:05``, ``1430``, a pillar label such as
    ``오시(11~13시)`` or ``午時``-style segment, and the words for "unknown".

    A label without minutes is read as the middle of its two-hour block, so
    ``오시`` becomes ``12:00``. Pass an exact time whenever you have one:
    the server corrects clock time to true solar time using the birth city,
    and the block a birth falls in can change near a boundary.
    """
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in _UNKNOWN_TIME or text.replace(" ", "") in _UNKNOWN_TIME:
        return None

    match = re.search(r"(\d{1,2})\s*:\s*(\d{2})", text)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        _check_hhmm(hour, minute, value)
        return f"{hour:02d}:{minute:02d}"

    match = re.search(r"(\d{1,2})\s*[-~–]\s*(\d{1,2})", text)
    if match:
        start, end = int(match.group(1)), int(match.group(2))
        _check_hhmm(start, 0, value)
        if not 0 <= end <= 24:
            raise ValueError(f"birth_time range end is out of bounds: {value!r}.")
        minutes = (start * 60 + ((end - start) % 24) * 30) % 1440
        return f"{minutes // 60:02d}:{minutes % 60:02d}"

    match = re.fullmatch(r"(\d{2})(\d{2})", text)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        _check_hhmm(hour, minute, value)
        return f"{hour:02d}:{minute:02d}"

    for name, start in _HOUR_BUCKETS:
        if name in text:
            return f"{(start + 1) % 24:02d}:00"

    raise ValueError(
        f"birth_time must look like '14:30', '1430' or '오시(11~13시)'; got {value!r}. "
        "Use null if the time of birth is unknown."
    )


def _check_hhmm(hour: int, minute: int, original: Any) -> None:
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"birth_time is not a valid clock time: {original!r}.")


def normalize_target_year(value: Any) -> int:
    """Accept 2027, '2027' or None -> 2027. The API accepts 1900..2100."""
    if value is None or str(value).strip() == "":
        return DEFAULT_TARGET_YEAR
    try:
        year = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f"target_year must be a year between 1900 and 2100; got {value!r}.") from exc
    if not 1900 <= year <= 2100:
        raise ValueError(f"target_year must be a year between 1900 and 2100; got {value!r}.")
    return year


def build_analyze_payload(
    *,
    name: str,
    birth_date: str,
    gender: str,
    requirements: str,
    birth_time: str | None = None,
    birth_city: str | None = None,
    calendar: str | None = "solar",
    lang: str | None = "en",
) -> dict[str, Any]:
    """Build the request body the API expects. Raises ``ValueError`` on bad input."""
    clean_name = str(name or "").strip()
    if not clean_name:
        raise ValueError("name is required.")
    clean_requirements = str(requirements or "").strip()
    if not clean_requirements:
        raise ValueError(
            "requirements is required: it says what to analyse, e.g. "
            "'spending habits, price sensitivity and impulse buying'."
        )

    payload: dict[str, Any] = {
        "name": clean_name[:100],
        "birth": normalize_birth_date(birth_date),
        "gender": normalize_gender(gender),
        "requirements": clean_requirements[:2000],
        "cal_type": normalize_calendar(calendar),
        "lang": normalize_lang(lang),
    }

    hour = normalize_birth_time(birth_time)
    if hour:
        payload["birth_hour"] = hour

    city = str(birth_city or "").strip()
    if city:
        payload["birth_city"] = city

    return payload


def _build_birth_payload(
    *,
    birth_date: str,
    birth_time: str | None = None,
    gender: str | None = None,
    birth_city: str | None = None,
    calendar: str | None = "solar",
    target_year: Any = None,
    lang: str | None = "en",
    use_eot: bool | None = None,
) -> dict[str, Any]:
    """Body shared by ``/api/saju/chart`` and ``/api/saju/newyear``."""
    payload: dict[str, Any] = {
        "birth": normalize_birth_date(birth_date),
        "cal_type": normalize_calendar(calendar),
        "target_year": normalize_target_year(target_year),
        "lang": normalize_lang(lang),
    }
    hour = normalize_birth_time(birth_time)
    if hour:
        payload["birth_hour"] = hour
    if gender is not None and str(gender).strip() != "":
        payload["gender"] = normalize_gender(gender)
    city = str(birth_city or "").strip()
    if city:
        payload["birth_city"] = city
    if use_eot is not None:
        payload["use_eot"] = bool(use_eot)
    return payload


def build_chart_payload(
    *,
    birth_date: str,
    birth_time: str | None = None,
    gender: str | None = None,
    birth_city: str | None = None,
    calendar: str | None = "solar",
    target_year: Any = None,
    lang: str | None = "en",
    use_eot: bool | None = None,
) -> dict[str, Any]:
    """Build the request body for ``POST /api/saju/chart``. Raises ``ValueError`` on bad input."""
    return _build_birth_payload(
        birth_date=birth_date, birth_time=birth_time, gender=gender, birth_city=birth_city,
        calendar=calendar, target_year=target_year, lang=lang, use_eot=use_eot,
    )


def build_newyear_payload(
    *,
    birth_date: str,
    birth_time: str | None = None,
    gender: str | None = None,
    birth_city: str | None = None,
    calendar: str | None = "solar",
    target_year: Any = None,
    lang: str | None = "en",
    use_eot: bool | None = None,
) -> dict[str, Any]:
    """Build the request body for ``POST /api/saju/newyear``. Raises ``ValueError`` on bad input."""
    return _build_birth_payload(
        birth_date=birth_date, birth_time=birth_time, gender=gender, birth_city=birth_city,
        calendar=calendar, target_year=target_year, lang=lang, use_eot=use_eot,
    )


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class BujasajuClient:
    """Small synchronous client.

    The API key is read from ``BUJASAJU_API_KEY`` at call time unless one is
    passed explicitly. A ``transport`` can be supplied for tests
    (``httpx.MockTransport``).
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self.base_url = (base_url or os.environ.get(BASE_URL_ENV) or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self._transport = transport

    # -- helpers ---------------------------------------------------------

    @property
    def api_key(self) -> str:
        key = self._api_key or os.environ.get(API_KEY_ENV, "")
        key = key.strip()
        if not key:
            raise BujasajuError(
                "No API key. Set the BUJASAJU_API_KEY environment variable.",
                code="missing_api_key",
                hint=(
                    "Get a free taste key in about 5 seconds (email only, no card — "
                    f"{FREE_TIER_DAYS} days, {FREE_TIER_CALLS_PER_PERIOD} calls in total, "
                    f"{FREE_TIER_CALLS_PER_DAY}/day, AI analyses {FREE_TIER_ANALYZE_PER_DAY}/day and "
                    f"{FREE_TIER_ANALYZE_TOTAL} in total, one key per IP and email): "
                    f"{FREE_KEY_URL}"
                ),
            )
        return key

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }

    def _request(self, method: str, path: str, *, json_body: Mapping[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout, transport=self._transport) as client:
                response = client.request(method, url, headers=self._headers(), json=json_body)
        except httpx.TimeoutException as exc:
            raise BujasajuError(
                f"The API did not answer within {self.timeout:.0f}s.",
                code="timeout",
                hint="The call may still have been billed. Check GET /usage before retrying.",
            ) from exc
        except httpx.HTTPError as exc:
            raise BujasajuError(
                f"Could not reach {url}: {type(exc).__name__}.",
                code="network_error",
            ) from exc

        return _parse_response(response)

    # -- endpoints -------------------------------------------------------

    def analyze(
        self,
        *,
        name: str,
        birth_date: str,
        gender: str,
        requirements: str,
        birth_time: str | None = None,
        birth_city: str | None = None,
        calendar: str | None = "solar",
        lang: str | None = "en",
    ) -> dict[str, Any]:
        """Call ``POST /api/personality/analyze`` and return the parsed body.

        One call costs 500 credits (one "call"); each 100 characters of
        ``requirements`` adds 100 credits. Free taste: 2 AI analyses per day
        and 5 in total over 7 days; paid plans have no daily cap. Never retried automatically:
        a retried call is a second billed call.
        """
        payload = build_analyze_payload(
            name=name,
            birth_date=birth_date,
            gender=gender,
            requirements=requirements,
            birth_time=birth_time,
            birth_city=birth_city,
            calendar=calendar,
            lang=lang,
        )
        return self._request("POST", ANALYZE_PATH, json_body=payload)

    def chart(
        self,
        *,
        birth_date: str,
        birth_time: str | None = None,
        gender: str | None = None,
        birth_city: str | None = None,
        calendar: str | None = "solar",
        target_year: Any = None,
        lang: str | None = "en",
        use_eot: bool | None = None,
    ) -> dict[str, Any]:
        """Call ``POST /api/saju/chart`` — four pillars chart, deterministic, no LLM.

        Paid keys: 100 credits (0.2 call). Free taste: 1 of the 5 daily free calls (35 in total over 7 days).
        """
        payload = build_chart_payload(
            birth_date=birth_date, birth_time=birth_time, gender=gender, birth_city=birth_city,
            calendar=calendar, target_year=target_year, lang=lang, use_eot=use_eot,
        )
        return self._request("POST", CHART_PATH, json_body=payload)

    def newyear(
        self,
        *,
        birth_date: str,
        birth_time: str | None = None,
        gender: str | None = None,
        birth_city: str | None = None,
        calendar: str | None = "solar",
        target_year: Any = None,
        lang: str | None = "en",
        use_eot: bool | None = None,
    ) -> dict[str, Any]:
        """Call ``POST /api/saju/newyear`` — new-year forecast (rule engine, no LLM).

        Paid keys: 500 credits (1 call). Free taste: 1 of the 5 daily free calls (35 in total over 7 days).
        """
        payload = build_newyear_payload(
            birth_date=birth_date, birth_time=birth_time, gender=gender, birth_city=birth_city,
            calendar=calendar, target_year=target_year, lang=lang, use_eot=use_eot,
        )
        return self._request("POST", NEWYEAR_PATH, json_body=payload)

    def usage(self) -> dict[str, Any]:
        """``GET /api/personality/usage`` — free, does not consume credits."""
        return self._request("GET", USAGE_PATH)

    def plans(self) -> dict[str, Any]:
        """``GET /api/personality/plans`` — public price list, no key needed."""
        with httpx.Client(timeout=self.timeout, transport=self._transport) as client:
            response = client.get(
                f"{self.base_url}{PLANS_PATH}",
                headers={"Accept": "application/json", "User-Agent": USER_AGENT},
            )
        return _parse_response(response)


def _parse_response(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        body = None

    if response.status_code >= 400 or (isinstance(body, dict) and body.get("status") == "error"):
        code = None
        message = response.reason_phrase or "request failed"
        if isinstance(body, dict):
            error = body.get("error") if isinstance(body.get("error"), dict) else {}
            code = str(error.get("code") or body.get("code") or "") or None
            message = str(error.get("message") or body.get("message") or message)
        raise BujasajuError(
            message,
            status=response.status_code,
            code=code,
            hint=_hint_for(response.status_code, code),
        )

    if not isinstance(body, dict):
        raise BujasajuError(
            "The API returned a non-JSON body.",
            status=response.status_code,
            code="bad_response",
        )
    return body


def _hint_for(status: int | None, code: str | None) -> str | None:
    if code in ("missing_api_key", "invalid_api_key", "invalid_api_key_format"):
        return f"Check BUJASAJU_API_KEY, or issue a free taste key here: {FREE_KEY_URL}"
    if code == "sandbox_expired":
        return (
            f"The free taste key runs for {FREE_TIER_DAYS} days. Free taste keys are issued once per IP and email "
            f"(no re-issue after expiry) — buy a plan ($19 for 30 days, see {PRICING_URL})."
        )
    if code in ("sandbox_exhausted", "no_active_plan", "plan_limit_reached"):
        return (
            f"Free taste keys include {FREE_TIER_CALLS_PER_PERIOD} calls over {FREE_TIER_DAYS} days "
            f"({FREE_TIER_CALLS_PER_DAY} calls/day · AI analyses {FREE_TIER_ANALYZE_PER_DAY}/day, {FREE_TIER_ANALYZE_TOTAL} total), "
            f"and one key per IP and email (no re-issue). "
            f"Plans are $19 for 30 days (see {PRICING_URL}); unused calls carry over on renewal."
        )
    if code == "sandbox_daily_limit":
        return (
            f"The free taste allows {FREE_TIER_CALLS_PER_DAY} calls per day (all free calls, including chart and newyear). "
            f"Try again tomorrow, or buy a plan ($19 / 30 days): {PRICING_URL}"
        )
    if code == "sandbox_analyze_daily_limit":
        return (
            f"The free taste includes {FREE_TIER_ANALYZE_PER_DAY} AI personality analyses (analyze) per day "
            f"({FREE_TIER_ANALYZE_TOTAL} in total over {FREE_TIER_DAYS} days). "
            f"Try again tomorrow, or buy a plan ($19 / 30 days) for unlimited daily AI analysis: {PRICING_URL}"
        )
    if code == "sandbox_analyze_total_limit":
        return (
            f"The free taste includes {FREE_TIER_ANALYZE_TOTAL} AI personality analyses (analyze) in total over {FREE_TIER_DAYS} days. "
            f"Buy a plan ($19 / 30 days) for unlimited daily AI analysis: {PRICING_URL}"
        )
    if code == "sandbox_ip_daily_limit":
        return (
            f"Free calls from this IP reached today's limit ({FREE_TIER_IP_PER_DAY}). "
            f"Try again tomorrow, or buy a plan ($19 / 30 days): {PRICING_URL}"
        )
    if code in ("sandbox_ip_already_issued", "already_issued"):
        return (
            "Free taste keys are issued once per IP and email for life (no re-issue after expiry). "
            f"Buy a plan ($19 / 30 days, see {PRICING_URL})."
        )
    if status == 400:
        return f"Request rejected. See the field list in {DOCS_URL}"
    return None


# ---------------------------------------------------------------------------
# Module-level convenience functions (share the environment-configured client)
# ---------------------------------------------------------------------------

def analyze_personality(**kwargs: Any) -> dict[str, Any]:
    """One-shot analyse call. Same arguments as :meth:`BujasajuClient.analyze`."""
    return BujasajuClient().analyze(**kwargs)


def chart(**kwargs: Any) -> dict[str, Any]:
    """One-shot four-pillars chart. Same arguments as :meth:`BujasajuClient.chart`."""
    return BujasajuClient().chart(**kwargs)


def newyear(**kwargs: Any) -> dict[str, Any]:
    """One-shot new-year forecast. Same arguments as :meth:`BujasajuClient.newyear`."""
    return BujasajuClient().newyear(**kwargs)


def get_usage() -> dict[str, Any]:
    """One-shot usage call."""
    return BujasajuClient().usage()


def list_plans() -> dict[str, Any]:
    """One-shot plans call."""
    return BujasajuClient().plans()
