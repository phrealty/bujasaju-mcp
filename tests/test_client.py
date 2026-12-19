"""Unit tests for the API client (no network: httpx.MockTransport)."""

from __future__ import annotations

import json

import httpx
import pytest

from bujasaju_mcp.client import (
    FREE_KEY_URL,
    BujasajuClient,
    BujasajuError,
    build_analyze_payload,
    build_chart_payload,
    build_newyear_payload,
    normalize_birth_date,
    normalize_birth_time,
    normalize_calendar,
    normalize_gender,
    normalize_lang,
    normalize_target_year,
)

FAKE_KEY = "bsaju_" + "0" * 32

OK_BODY = {
    "status": "success",
    "data": {
        "subject": {"name": "Hong Gil-dong", "birth": "1990-03-15", "gender": "남"},
        "saju_basics": {
            "ohang": {"금": 2, "목": 1, "수": 1, "화": 3, "토": 1},
            "umyang": "양",
            "ilgan": "壬 (임수 - 양수)",
            "twelve_animal": "말띠 (午)",
            "summary": "A dynamic temperament with inclusiveness and wisdom.",
        },
        "analysis": {"Overall Spending Tendencies": "Rationality and impulsiveness coexist."},
        "recommendations": ["Develop a budget plan", "Apply the 24-hour rule"],
        "cautions": ["Be wary of conspicuous consumption"],
    },
    "credits_used": 500,
    "calls_remaining": 99,
    "plan_id": "api_starter29",
    "period_end": "2027-01-06 12:00:00",
    "quota_remaining": 49500,
}


def client_with(handler, **kwargs) -> BujasajuClient:
    return BujasajuClient(
        api_key=kwargs.pop("api_key", FAKE_KEY),
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "value,expected",
    [
        ("male", "남"), ("M", "남"), ("Man", "남"), ("남", "남"), ("남성", "남"),
        ("female", "여"), ("f", "여"), ("woman", "여"), ("여", "여"), ("여성", "여"),
    ],
)
def test_gender_aliases(value, expected):
    assert normalize_gender(value) == expected


def test_gender_rejects_unknown():
    with pytest.raises(ValueError, match="gender"):
        normalize_gender("unknown")


@pytest.mark.parametrize(
    "value,expected",
    [
        ("14:30", "14:30"),
        ("9:05", "09:05"),
        ("1430", "14:30"),
        ("오시(11~13시)", "12:00"),
        ("오시", "12:00"),
        ("자시", "00:00"),
        ("해시(21~23시)", "22:00"),
        ("unknown", None),
        ("모름", None),
        (None, None),
        ("", None),
    ],
)
def test_birth_time(value, expected):
    assert normalize_birth_time(value) == expected


def test_birth_time_rejects_garbage():
    with pytest.raises(ValueError, match="birth_time"):
        normalize_birth_time("around noon")
    with pytest.raises(ValueError):
        normalize_birth_time("25:00")


@pytest.mark.parametrize(
    "value,expected",
    [("1990-03-15", "1990-03-15"), ("1990/3/5", "1990-03-05"), ("1990.03.15", "1990-03-15")],
)
def test_birth_date(value, expected):
    assert normalize_birth_date(value) == expected


def test_birth_date_rejects_bad_values():
    with pytest.raises(ValueError):
        normalize_birth_date("15/03/1990")
    with pytest.raises(ValueError):
        normalize_birth_date("1990-02-30")


@pytest.mark.parametrize(
    "value,expected",
    [("solar", "양력"), ("lunar", "음력"), ("lunar_leap", "음력윤달"), ("윤달", "음력윤달"),
     (None, "양력")],
)
def test_calendar(value, expected):
    assert normalize_calendar(value) == expected


def test_calendar_rejects_unknown():
    with pytest.raises(ValueError):
        normalize_calendar("julian")


@pytest.mark.parametrize(
    "value,expected",
    [("ko", "ko"), ("KR", "ko"), ("ja", "ja"), ("jp", "ja"), ("zh-cn", "zh"), ("es", "es"),
     (None, "en")],
)
def test_lang(value, expected):
    assert normalize_lang(value) == expected


def test_lang_rejects_unknown():
    with pytest.raises(ValueError):
        normalize_lang("fr")


# ---------------------------------------------------------------------------
# Payload
# ---------------------------------------------------------------------------

def test_payload_has_no_key_and_uses_api_field_names():
    payload = build_analyze_payload(
        name="Hong Gil-dong",
        birth_date="1990/3/15",
        gender="Male",
        requirements="spending habits",
        birth_time="6:10",
        birth_city="Busan",
        calendar="solar",
        lang="en",
    )
    assert payload == {
        "name": "Hong Gil-dong",
        "birth": "1990-03-15",
        "gender": "남",
        "requirements": "spending habits",
        "cal_type": "양력",
        "lang": "en",
        "birth_hour": "06:10",
        "birth_city": "Busan",
    }
    assert "api_key" not in payload


def test_payload_omits_unknown_time_and_empty_city():
    payload = build_analyze_payload(
        name="A", birth_date="1990-03-15", gender="female",
        requirements="x", birth_time=None, birth_city="  ",
    )
    assert "birth_hour" not in payload
    assert "birth_city" not in payload


def test_payload_requires_name_and_requirements():
    with pytest.raises(ValueError, match="name"):
        build_analyze_payload(name=" ", birth_date="1990-03-15", gender="male", requirements="x")
    with pytest.raises(ValueError, match="requirements"):
        build_analyze_payload(name="A", birth_date="1990-03-15", gender="male", requirements="")


def test_payload_truncates_to_api_limits():
    payload = build_analyze_payload(
        name="n" * 500, birth_date="1990-03-15", gender="male", requirements="r" * 3000,
    )
    assert len(payload["name"]) == 100
    assert len(payload["requirements"]) == 2000


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

def test_analyze_success():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["url"] = str(request.url)
        seen["headers"] = dict(request.headers)
        seen["json"] = json.loads(request.content)
        return httpx.Response(200, json=OK_BODY)

    body = client_with(handler).analyze(
        name="Hong Gil-dong",
        birth_date="1990-03-15",
        gender="male",
        requirements="spending habits",
        birth_time="오시(11~13시)",
        birth_city="Seoul",
    )

    assert body["status"] == "success"
    assert body["data"]["saju_basics"]["ohang"]["화"] == 3
    assert seen["method"] == "POST"
    assert seen["url"] == "https://bujasaju.net/api/personality/analyze"
    assert seen["headers"]["authorization"] == f"Bearer {FAKE_KEY}"
    assert seen["json"]["birth_hour"] == "12:00"
    assert seen["json"]["gender"] == "남"
    assert seen["json"]["lang"] == "en"
    assert "api_key" not in seen["json"]


def test_analyze_does_not_retry(monkeypatch):
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(500, json={"status": "error", "message": "boom"})

    with pytest.raises(BujasajuError):
        client_with(handler).analyze(
            name="A", birth_date="1990-03-15", gender="male", requirements="x",
        )
    assert calls["n"] == 1, "a retried POST would be billed twice"


@pytest.mark.parametrize(
    "status,code,needle",
    [
        (401, "missing_api_key", FREE_KEY_URL),
        (401, "invalid_api_key", "BUJASAJU_API_KEY"),
        (402, "no_active_plan", "$19"),
        (402, "sandbox_expired", "7 days"),
        (429, "sandbox_daily_limit", "5 calls per day"),
        (429, "sandbox_analyze_daily_limit", "2 AI personality analyses"),
        (429, "sandbox_analyze_total_limit", "5 AI personality analyses"),
        (429, "sandbox_ip_daily_limit", "15"),
        (429, "sandbox_exhausted", "$19"),
        (429, "sandbox_ip_already_issued", "once per IP and email"),
        (409, "already_issued", "once per IP and email"),
    ],
)
def test_error_codes_map_to_helpful_hints(status, code, needle):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"status": "error", "code": code, "message": "Nope."})

    with pytest.raises(BujasajuError) as info:
        client_with(handler).analyze(
            name="A", birth_date="1990-03-15", gender="male", requirements="x",
        )
    error = info.value
    assert error.status == status
    assert error.code == code
    assert "Nope." in str(error)
    assert needle in str(error)


def test_key_only_travels_in_the_auth_header():
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = request.content.decode()
        seen["headers"] = dict(request.headers)
        return httpx.Response(200, json=OK_BODY)

    client_with(handler).analyze(
        name="A", birth_date="1990-03-15", gender="male", requirements="x",
    )
    assert FAKE_KEY not in seen["url"]
    assert FAKE_KEY not in seen["body"]
    assert seen["headers"]["authorization"] == f"Bearer {FAKE_KEY}"


def test_missing_key_fails_before_the_request(monkeypatch):
    monkeypatch.delenv("BUJASAJU_API_KEY", raising=False)

    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover
        raise AssertionError("no request should be sent without a key")

    with pytest.raises(BujasajuError) as info:
        client_with(handler, api_key=None).analyze(
            name="A", birth_date="1990-03-15", gender="male", requirements="x",
        )
    assert info.value.code == "missing_api_key"
    assert FREE_KEY_URL in str(info.value)


def test_non_json_body_is_reported_cleanly():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(502, text="<html>bad gateway</html>")

    with pytest.raises(BujasajuError) as info:
        client_with(handler).analyze(
            name="A", birth_date="1990-03-15", gender="male", requirements="x",
        )
    assert info.value.status == 502


def test_network_error_is_wrapped():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("dns")

    with pytest.raises(BujasajuError) as info:
        client_with(handler).analyze(
            name="A", birth_date="1990-03-15", gender="male", requirements="x",
        )
    assert info.value.code == "network_error"


def test_usage_and_plans_paths():
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"status": "ok"})

    client = client_with(handler)
    assert client.usage()["status"] == "ok"
    assert client.plans()["status"] == "ok"
    assert seen == [
        "https://bujasaju.net/api/personality/usage",
        "https://bujasaju.net/api/personality/plans",
    ]


def test_base_url_can_be_overridden(monkeypatch):
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"status": "ok"})

    client_with(handler, base_url="https://staging.example.com/").usage()
    assert seen == ["https://staging.example.com/api/personality/usage"]


def test_base_url_from_environment(monkeypatch):
    monkeypatch.setenv("BUJASAJU_BASE_URL", "https://staging.example.com")
    client = BujasajuClient(api_key=FAKE_KEY)
    assert client.base_url == "https://staging.example.com"


# ---------------------------------------------------------------------------
# chart / newyear (deterministic endpoints)
# ---------------------------------------------------------------------------

def test_chart_payload_uses_api_field_names():
    payload = build_chart_payload(
        birth_date="1992/7/8",
        birth_time="6:40",
        gender="Female",
        birth_city="Busan",
        calendar="lunar",
        target_year=2027,
        lang="ja",
        use_eot=False,
    )
    assert payload == {
        "birth": "1992-07-08",
        "cal_type": "음력",
        "target_year": 2027,
        "lang": "ja",
        "birth_hour": "06:40",
        "gender": "여",
        "birth_city": "Busan",
        "use_eot": False,
    }
    assert "api_key" not in payload


def test_newyear_payload_defaults():
    payload = build_newyear_payload(birth_date="1990-03-15")
    assert payload == {"birth": "1990-03-15", "cal_type": "양력", "target_year": 2027, "lang": "en"}
    assert "birth_hour" not in payload
    assert "gender" not in payload
    assert "use_eot" not in payload


def test_chart_payload_rejects_bad_values():
    with pytest.raises(ValueError, match="target_year"):
        build_chart_payload(birth_date="1990-03-15", target_year=1800)
    with pytest.raises(ValueError, match="birth_date"):
        build_chart_payload(birth_date="15/03/1990")
    with pytest.raises(ValueError, match="lang"):
        build_chart_payload(birth_date="1990-03-15", lang="fr")


@pytest.mark.parametrize("value,expected", [(None, 2027), ("", 2027), (2027, 2027), ("2030", 2030)])
def test_target_year(value, expected):
    assert normalize_target_year(value) == expected


def test_chart_and_newyear_paths_and_bodies():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), json.loads(request.content)))
        return httpx.Response(200, json={"status": "success", "data": {}})

    client = client_with(handler)
    assert client.chart(birth_date="1992-07-08", birth_time="06:40", gender="female")["status"] == "success"
    assert client.newyear(birth_date="1992-07-08", target_year=2028)["status"] == "success"
    assert seen[0][0] == "https://bujasaju.net/api/saju/chart"
    assert seen[0][1]["birth"] == "1992-07-08"
    assert seen[0][1]["gender"] == "여"
    assert seen[0][1]["birth_hour"] == "06:40"
    assert seen[1][0] == "https://bujasaju.net/api/saju/newyear"
    assert seen[1][1]["target_year"] == 2028


def test_chart_error_maps_to_hint():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"status": "error", "code": "sandbox_daily_limit", "message": "Nope."})

    with pytest.raises(BujasajuError) as info:
        client_with(handler).chart(birth_date="1992-07-08")
    assert info.value.code == "sandbox_daily_limit"
    assert "5 calls per day" in str(info.value)
