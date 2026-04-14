# ruff: noqa: E402
from __future__ import annotations

from pathlib import Path
import sys

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.remote_sources import RemoteFetchError, _normalize_remote_error, resolve_remote_line


def test_normalize_remote_error_rate_limit_and_permission() -> None:
    e1 = _normalize_remote_error("s", RuntimeError("HTTP 400 code=99991400 rate limited"))
    e2 = _normalize_remote_error("s", RuntimeError("code=1770032 forbidden"))
    assert e1.error_kind == "rate_limit"
    assert e2.error_kind == "permission"


def test_normalize_remote_error_timeout_and_connection() -> None:
    req = httpx.Request("GET", "https://example.com")
    timeout_err = httpx.ReadTimeout("timeout", request=req)
    conn_err = httpx.ConnectError("conn failed", request=req)
    n1 = _normalize_remote_error("s", timeout_err)
    n2 = _normalize_remote_error("s", conn_err)
    assert n1.error_kind == "timeout"
    assert n2.error_kind == "connection"


def test_resolve_remote_line_invalid_input() -> None:
    with pytest.raises(RemoteFetchError) as ei:
        resolve_remote_line("not-a-url")
    assert ei.value.error_kind == "invalid_input"
