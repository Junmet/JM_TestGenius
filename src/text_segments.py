"""
长文档分段：用于分段大纲（overlap 减少边界处测试点丢失）。
"""
from __future__ import annotations


def _boundary_score(text: str, idx: int) -> int:
    """语义边界评分：分值越高越优先作为切分点。"""
    if idx <= 0 or idx >= len(text):
        return -1
    score = 0
    left2 = text[max(0, idx - 2) : idx]
    left1 = text[idx - 1 : idx]
    right2 = text[idx : min(len(text), idx + 2)]
    if left2 == "\n\n":
        score += 120
    if left1 == "\n":
        score += 70
    if left1 in ("。", "！", "？", ".", "!", "?"):
        score += 45
    if right2.startswith("#"):
        score += 40
    return score


def _pick_semantic_end(text: str, start: int, segment_size: int, overlap: int) -> int:
    n = len(text)
    hard_end = min(n, start + segment_size)
    if hard_end >= n:
        return n
    min_end = min(n, start + max(1, segment_size // 2))
    if min_end >= hard_end:
        return hard_end

    best_idx = hard_end
    best_score = -1
    for idx in range(min_end, hard_end + 1):
        sc = _boundary_score(text, idx)
        if sc > best_score:
            best_idx = idx
            best_score = sc

    # 找不到语义边界时回退固定窗口
    if best_score <= 0:
        return hard_end
    return best_idx


def segment_ranges(*, full_length: int, segment_size: int, overlap: int) -> list[tuple[int, int]]:
    """
    返回半开区间 [start, end) 列表，覆盖 [0, full_length)。
    segment_size：每段最大长度；overlap：相邻段重叠字符数（>=0）。
    """
    if full_length <= 0:
        return []
    if segment_size <= 0:
        raise ValueError("segment_size 必须为正")
    ov = max(0, min(overlap, segment_size - 1))
    ranges: list[tuple[int, int]] = []
    start = 0
    while start < full_length:
        end = min(full_length, start + segment_size)
        ranges.append((start, end))
        if end >= full_length:
            break
        start = end - ov
        if start < 0:
            start = 0
        if ranges and start <= ranges[-1][0]:
            start = ranges[-1][1]
    return ranges


def slice_segments(
    text: str,
    segment_size: int,
    overlap: int,
    *,
    prefer_semantic: bool = False,
) -> list[tuple[int, int, str]]:
    """返回 (start, end, chunk_text)。"""
    if not prefer_semantic:
        n = len(text)
        specs = segment_ranges(full_length=n, segment_size=segment_size, overlap=overlap)
        return [(a, b, text[a:b]) for a, b in specs]

    n = len(text)
    if n <= 0:
        return []
    if segment_size <= 0:
        raise ValueError("segment_size 必须为正")
    ov = max(0, min(overlap, segment_size - 1))

    out: list[tuple[int, int, str]] = []
    start = 0
    while start < n:
        end = _pick_semantic_end(text, start, segment_size, ov)
        if end <= start:
            end = min(n, start + segment_size)
        out.append((start, end, text[start:end]))
        if end >= n:
            break
        next_start = max(0, end - ov)
        if next_start <= start:
            next_start = end
        start = next_start
    return out
