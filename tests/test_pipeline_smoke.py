# ruff: noqa: E402
from __future__ import annotations

from pathlib import Path
import sys
import types
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if "fitz" not in sys.modules:
    sys.modules["fitz"] = types.ModuleType("fitz")
if "langchain_openai" not in sys.modules:
    fake = types.ModuleType("langchain_openai")

    class _ChatOpenAI:  # pragma: no cover - test stub
        pass

    fake.ChatOpenAI = _ChatOpenAI
    sys.modules["langchain_openai"] = fake

from src.config import AppConfig
from src.llm import OutlineResult
from src.models import TestCase as CaseModel
from src.parsers import ParsedDocument
from src.pipeline import PipelineConfig, run_pipeline
from src.usage import UsageBudgetExceeded, UsageTracker


def _fake_outline(*, source_name: str, **kwargs):
    return OutlineResult(
        source_name=source_name,
        language="zh",
        context_summary="ctx",
        mindmap_mermaid="mindmap\n  root((x))",
        test_points=["P1"],
        assumptions=[],
        risks=[],
        out_of_scope=[],
    )


def _fake_batch(**kwargs):
    tc = CaseModel(
        id="TC-001",
        priority="P1",
        module="M",
        title="T",
        summary="S",
        preconditions="",
        steps=["step"],
        expected=["ok"],
        actual_result="",
        test_type="功能",
        data="",
        remarks="",
    )
    return SimpleNamespace(test_cases=[tc])


def test_pipeline_smoke_happy_path_injected_dependencies(tmp_path: Path) -> None:
    cfg = AppConfig(
        provider="deepseek",
        api_key="k",
        base_url="https://example.com",
        model="fake",
        language="zh",
        timeout=10,
        max_tokens=1000,
    )
    pcfg = PipelineConfig(
        output_dir=tmp_path,
        encoding="utf-8",
        language="zh",
        max_cases=1,
        batch_size=1,
        max_chars=1000,
    )
    docs = [ParsedDocument(path=Path("a.md"), text="hello")]

    result = run_pipeline(
        documents=docs,
        cfg=cfg,
        llm=object(),  # type: ignore[arg-type]
        config=pcfg,
        usage=UsageTracker(),
        generate_outline_fn=_fake_outline,
        generate_cases_batch_fn=_fake_batch,
        write_outputs_fn=lambda *_args, **_kwargs: [tmp_path / "a.testcases.md"],
    )

    assert result.success_count == 1
    assert result.fail_count == 0
    assert result.outcomes[0].ok is True
    assert result.outcomes[0].output_paths


def test_pipeline_budget_branch_sets_budget_error(tmp_path: Path) -> None:
    cfg = AppConfig(
        provider="deepseek",
        api_key="k",
        base_url="https://example.com",
        model="fake",
        language="zh",
        timeout=10,
        max_tokens=1000,
    )
    pcfg = PipelineConfig(
        output_dir=tmp_path,
        encoding="utf-8",
        language="zh",
        max_cases=1,
        batch_size=1,
        max_chars=1000,
        max_total_tokens=1,
    )
    docs = [ParsedDocument(path=Path("a.md"), text="hello")]

    def always_budget(*_args, **_kwargs) -> None:
        raise UsageBudgetExceeded("over")

    result = run_pipeline(
        documents=docs,
        cfg=cfg,
        llm=object(),  # type: ignore[arg-type]
        config=pcfg,
        usage=UsageTracker(),
        generate_outline_fn=_fake_outline,
        generate_cases_batch_fn=_fake_batch,
        write_outputs_fn=lambda *_args, **_kwargs: [tmp_path / "a.testcases.md"],
        check_usage_budget_fn=always_budget,
    )

    assert result.fail_count == 1
    assert result.outcomes[0].error_kind == "budget"


def test_pipeline_chunked_outline_uses_semantic_segments(monkeypatch, tmp_path: Path) -> None:
    cfg = AppConfig(
        provider="deepseek",
        api_key="k",
        base_url="https://example.com",
        model="fake",
        language="zh",
        timeout=10,
        max_tokens=1000,
    )
    pcfg = PipelineConfig(
        output_dir=tmp_path,
        encoding="utf-8",
        language="zh",
        max_cases=1,
        batch_size=1,
        max_chars=10,
        chunked_outline=True,
    )
    docs = [ParsedDocument(path=Path("a.md"), text="x" * 30)]
    seen = {"prefer_semantic": None}

    def fake_slice(text: str, segment_size: int, overlap: int, *, prefer_semantic: bool = False):
        seen["prefer_semantic"] = prefer_semantic
        return [(0, len(text), text)]

    monkeypatch.setattr("src.pipeline.slice_segments", fake_slice)

    result = run_pipeline(
        documents=docs,
        cfg=cfg,
        llm=object(),  # type: ignore[arg-type]
        config=pcfg,
        usage=UsageTracker(),
        generate_outline_fn=_fake_outline,
        generate_cases_batch_fn=_fake_batch,
        write_outputs_fn=lambda *_args, **_kwargs: [tmp_path / "a.testcases.md"],
    )

    assert seen["prefer_semantic"] is True
    assert result.success_count == 1
