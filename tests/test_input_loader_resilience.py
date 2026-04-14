# ruff: noqa: E402
from __future__ import annotations

from pathlib import Path
import sys
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if "fitz" not in sys.modules:
    sys.modules["fitz"] = types.ModuleType("fitz")

from src.input_loader import collect_parsed_documents, normalize_url_lines
from src.remote_sources import RemoteFetchError


def test_collect_parsed_documents_partial_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    src = tmp_path / "req.txt"
    src.write_text("hello", encoding="utf-8")

    def fake_resolve(line: str, *, timeout: float = 60.0) -> tuple[str, str]:
        if "bad" in line:
            raise RemoteFetchError(source=line, error_kind="connection", message="network down")
        return "remote_ok", "remote text"

    monkeypatch.setattr("src.input_loader.resolve_remote_line", fake_resolve)

    result = collect_parsed_documents(
        local_files=[src],
        url_lines=["https://good.example.com", "https://bad.example.com"],
        encoding="utf-8",
    )

    assert len(result.parsed_docs) == 2
    assert any(o.ok for o in result.source_outcomes)
    assert any((not o.ok) and o.error_kind == "connection" for o in result.source_outcomes)
    assert any((not o.ok) and "network down" in (o.message or "") for o in result.source_outcomes)


def test_collect_parsed_documents_all_failed_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def always_fail(line: str, *, timeout: float = 60.0) -> tuple[str, str]:
        raise RemoteFetchError(source=line, error_kind="auth", message="unauthorized")

    monkeypatch.setattr("src.input_loader.resolve_remote_line", always_fail)

    with pytest.raises(RuntimeError, match="没有可用的需求来源"):
        collect_parsed_documents(
            local_files=[],
            url_lines=["https://a.example.com", "https://b.example.com"],
            encoding="utf-8",
        )


def test_collect_parsed_documents_all_local_parse_failed_raises(tmp_path: Path) -> None:
    bad = tmp_path / "broken.txt"
    bad.write_text("x", encoding="utf-8")

    with pytest.raises(RuntimeError, match="没有可用的需求来源"):
        collect_parsed_documents(
            local_files=[bad],
            url_lines=[],
            encoding="definitely-bad-encoding",
        )


def test_normalize_url_lines_regression() -> None:
    raw = ["  ", "# comment", " https://a.example.com ", "feishu:xxx", "\t#x"]
    assert normalize_url_lines(raw) == ["https://a.example.com", "feishu:xxx"]
