"""
合并本地文件与远程 URL/Wiki 行为一组 ParsedDocument，供流水线消费。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from .parsers import ParsedDocument, parse_document, parsed_document_from_text
from .remote_sources import RemoteFetchError, resolve_remote_line

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SourceOutcome:
    source: str
    source_type: str  # local | remote
    ok: bool
    error_kind: str | None = None
    message: str | None = None


@dataclass(frozen=True)
class CollectedDocuments:
    parsed_docs: list[ParsedDocument]
    source_outcomes: list[SourceOutcome]


def normalize_url_lines(raw_lines: list[str]) -> list[str]:
    """
    去空行、以 # 开头的注释行，与 collect_parsed_documents 中过滤规则一致。
    用于 CLI 在统计与校验前与真实远程条数对齐（urls.txt 里常见空行分隔）。
    """
    out: list[str] = []
    for line in raw_lines:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        out.append(s)
    return out


def collect_parsed_documents(
    *,
    local_files: list[Path],
    url_lines: list[str],
    encoding: str,
    http_timeout: float = 60.0,
) -> CollectedDocuments:
    out: list[ParsedDocument] = []
    outcomes: list[SourceOutcome] = []
    for path in local_files:
        try:
            out.append(parse_document(path, encoding=encoding))
            outcomes.append(SourceOutcome(source=path.name, source_type="local", ok=True))
        except Exception as e:
            logger.exception("本地文档解析失败：%s", path)
            outcomes.append(
                SourceOutcome(
                    source=path.name,
                    source_type="local",
                    ok=False,
                    error_kind="parse",
                    message=str(e)[:300],
                )
            )

    for line in url_lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            stem, text = resolve_remote_line(line, timeout=http_timeout)
        except RemoteFetchError as e:
            logger.exception("远程拉取失败：%s", line[:120])
            outcomes.append(
                SourceOutcome(
                    source=line[:120],
                    source_type="remote",
                    ok=False,
                    error_kind=e.error_kind,
                    message=e.message[:300],
                )
            )
            continue
        except Exception as e:
            logger.exception("远程拉取失败：%s", line[:120])
            outcomes.append(
                SourceOutcome(
                    source=line[:120],
                    source_type="remote",
                    ok=False,
                    error_kind="other",
                    message=str(e)[:300],
                )
            )
            continue
        if not (text or "").strip():
            outcomes.append(
                SourceOutcome(
                    source=line[:120],
                    source_type="remote",
                    ok=False,
                    error_kind="empty",
                    message="远程内容为空",
                )
            )
            continue
        doc = parsed_document_from_text(stem, text)
        out.append(doc)
        outcomes.append(SourceOutcome(source=line[:120], source_type="remote", ok=True))
        logger.info("已拉取远程需求：%s → %s（%d 字）", line[:80], doc.path.name, len(text))

    if not out:
        failed = [o for o in outcomes if not o.ok]
        detail = "; ".join(
            [f"{o.source_type}:{o.source}({o.error_kind or 'other'})" for o in failed[:5]]
        )
        raise RuntimeError(f"没有可用的需求来源。失败详情：{detail}" if detail else "没有可用的需求来源。")

    fail_count = len([o for o in outcomes if not o.ok])
    if fail_count:
        logger.warning("来源加载部分失败：成功=%d 失败=%d", len(outcomes) - fail_count, fail_count)

    return CollectedDocuments(parsed_docs=out, source_outcomes=outcomes)
