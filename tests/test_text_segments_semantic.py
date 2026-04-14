# ruff: noqa: E402
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.text_segments import slice_segments


def test_slice_segments_prefers_semantic_boundary() -> None:
    text = (
        "# 模块A\n"
        "这里是第一段描述。" * 10
        + "\n\n"
        + "## 模块B\n"
        + "这里是第二段描述。" * 10
    )
    parts = slice_segments(text, segment_size=80, overlap=8, prefer_semantic=True)
    assert len(parts) >= 2
    first_end = parts[0][1]
    # 在可选情况下应优先命中语义边界，而非固定落在硬切位置
    assert first_end != 80


def test_slice_segments_semantic_keeps_overlap_and_coverage() -> None:
    text = ("段落A。" * 40) + "\n\n" + ("段落B。" * 40)
    parts = slice_segments(text, segment_size=120, overlap=12, prefer_semantic=True)
    assert parts[1][0] < parts[0][1]
    covered = set()
    for a, b, _ in parts:
        covered.update(range(a, b))
    assert covered == set(range(len(text)))


def test_slice_segments_semantic_fallback_to_fixed_window() -> None:
    text = "x" * 220
    parts = slice_segments(text, segment_size=100, overlap=10, prefer_semantic=True)
    assert parts[0][0] == 0
    assert parts[0][1] == 100
