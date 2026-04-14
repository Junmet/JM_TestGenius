# ruff: noqa: E402
from __future__ import annotations

from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if "langchain_openai" not in sys.modules:
    fake = types.ModuleType("langchain_openai")

    class _ChatOpenAI:  # pragma: no cover - test stub
        pass

    fake.ChatOpenAI = _ChatOpenAI
    sys.modules["langchain_openai"] = fake

from src.pipeline import FileOutcome, PipelineConfig, PipelineResult
from src.task_summary import build_task_summary
from src.usage import UsageTracker


def test_build_task_summary_default_source_load_uses_pipeline_counts() -> None:
    result = PipelineResult(
        success_count=2,
        fail_count=1,
        total_files=3,
        usage=UsageTracker(),
        outcomes=[
            FileOutcome(path=Path("a.md"), ok=True),
            FileOutcome(path=Path("b.md"), ok=True),
            FileOutcome(path=Path("c.md"), ok=False, error_kind="other"),
        ],
        total_elapsed_seconds=1.2,
    )
    cfg = PipelineConfig(
        output_dir=Path("."),
        encoding="utf-8",
        language="zh",
        max_cases=10,
        batch_size=2,
        max_chars=1000,
    )

    summary = build_task_summary(result=result, config=cfg)
    source_load = summary["source_load"]

    assert source_load["total_sources"] == 3
    assert source_load["succeeded"] == 2
    assert source_load["failed"] == 1
    assert source_load["skipped"] == 0
    assert source_load["failures"] == []


def test_build_task_summary_keeps_provided_source_load() -> None:
    result = PipelineResult(
        success_count=1,
        fail_count=0,
        total_files=1,
        usage=UsageTracker(),
        outcomes=[FileOutcome(path=Path("a.md"), ok=True)],
        total_elapsed_seconds=0.4,
    )
    cfg = PipelineConfig(
        output_dir=Path("."),
        encoding="utf-8",
        language="zh",
        max_cases=10,
        batch_size=2,
        max_chars=1000,
    )
    custom = {
        "total_sources": 4,
        "succeeded": 3,
        "failed": 1,
        "skipped": 0,
        "failures": [{"source": "x", "error_kind": "connection"}],
    }

    summary = build_task_summary(result=result, config=cfg, source_load=custom)
    assert summary["source_load"] == custom
