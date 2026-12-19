"""Repository hygiene: package metadata files, registry manifests, and no secrets."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".py", ".md", ".toml", ".yaml", ".yml", ".json", ".txt", ".example"}
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "dist", "build"}

#: Real keys look like bsaju_<32+ chars> or sbx_<32+ chars>. Placeholders such as
#: bsaju_xxxxxxxx and the all-zero test key do not match.
KEY_PATTERN = re.compile(r"\b(?:bsaju|sbx)_[A-Za-z0-9]{20,}\b")


def repo_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix in TEXT_SUFFIXES or path.name in {"LICENSE", ".gitignore", ".env.example"}:
            files.append(path)
    return files


def test_required_files_exist():
    for name in (
        "README.md", "LICENSE", "pyproject.toml", "smithery.yaml", "glama.json",
        "server.py", "bujasaju_mcp/__init__.py", "bujasaju_mcp/client.py",
        "bujasaju_mcp/server.py", ".env.example", ".gitignore",
    ):
        assert (ROOT / name).is_file(), f"missing {name}"


def test_no_api_keys_are_committed():
    offenders = []
    for path in repo_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in KEY_PATTERN.finditer(text):
            token = match.group(0)
            if set(token.split("_", 1)[1]) <= set("0x"):  # bsaju_000..., bsaju_xxxx...
                continue
            offenders.append(f"{path.relative_to(ROOT)}: {token[:12]}...")
    assert not offenders, "possible API key in the repo: " + ", ".join(offenders)


def test_license_is_mit():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in text
    assert "Permission is hereby granted, free of charge" in text


def test_glama_manifest():
    data = json.loads((ROOT / "glama.json").read_text(encoding="utf-8"))
    assert data["$schema"] == "https://glama.ai/mcp/schemas/server.json"
    assert data["maintainers"] and all(isinstance(name, str) for name in data["maintainers"])


def test_smithery_manifest():
    yaml = pytest.importorskip("yaml")
    data = yaml.safe_load((ROOT / "smithery.yaml").read_text(encoding="utf-8"))
    start = data["startCommand"]
    assert start["type"] == "stdio"
    schema = start["configSchema"]
    assert schema["type"] == "object"
    assert "bujasajuApiKey" in schema["properties"]
    assert schema["properties"]["bujasajuApiKey"].get("description")
    # A missing key should surface as the API's own 401 with a hint, not as a
    # configuration error, so the field stays optional.
    assert "required" not in schema or "bujasajuApiKey" not in schema.get("required", [])
    assert "commandFunction" in start
    assert "BUJASAJU_API_KEY" in start["commandFunction"]


def test_pyproject_metadata():
    import tomllib

    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    assert project["name"] == "bujasaju-mcp"
    assert project["description"]
    deps = " ".join(project["dependencies"])
    assert "mcp" in deps and "<2" in deps, "pin mcp<2: FastMCP moved to MCPServer in v2"
    assert any("httpx" in dep for dep in project["dependencies"])
    assert project["scripts"]["bujasaju-mcp"] == "bujasaju_mcp.server:main"
    assert project["license"] == "MIT"
    assert data["project"]["urls"]["Homepage"].startswith("https://bujasaju.net")


def test_readme_carries_the_required_links_and_limits():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "https://bujasaju.net/en/api-personality.html#sandbox" in text
    assert "$19" in text
    assert "PayPal" in text
    assert "BUJASAJU_API_KEY" in text
    assert "MIT" in text
    # Honesty rule: computed fields only are deterministic.
    assert "same birth data" in text.lower() or "deterministic" in text.lower()
    assert "reference" in text.lower()
    # Positioning + free taste tier that the API actually serves (checked live 2026-12-19).
    assert "35 calls" in text and "7 days" in text
    assert "5 per day" in text or "5/day" in text
    assert "2 AI analyses/day" in text and "5 in total" in text
    assert "once per IP and email" in text or "one key per IP and email" in text
    assert "true solar time" in text.lower()
    assert "chart" in text and "newyear" in text


def test_readme_korean_summary_present():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "국문 요약" in text
