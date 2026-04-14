# 变更日志

本文档记录项目的重要变更。

## [1.1.0] - 2026-04-15（规划中）

### 新增
- 新增 V1.1 范围实施计划文档：`docs/superpowers/plans/2026-04-15-v1.1-scope-b.md`（中文版）。
- 新增 V1 基线能力说明文档：`V1_BASELINE.md`。

### 计划变更
- 提升输入来源加载鲁棒性（支持部分失败继续 + 结构化结果汇总）。
- 补齐 pipeline 关键路径冒烟/回归测试。
- 优化长文本分段大纲路径的语义分段策略。

## [0.1.0] - 当前基线版本

### 已有能力
- 多来源输入：本地文件（`docx`、`md`、`markdown`、`txt`、`pdf`）与远程来源（`HTTP`、`Confluence`、`飞书`）。
- 两阶段生成流程：先生成大纲，再批量生成测试用例。
- 默认输出：`xmind`、`testcases.md`、`testcases.xlsx`、`meta.md`。
- 可选导出模板：`csv`、`zentao`、`testlink`、`jira`。
- 双入口运行：CLI（`python -m src.main`）与 Streamlit Web（`streamlit run src/streamlit_app.py`）。

### 工程质量
- CI 基线检查：`ruff check .`、`pytest`、README 默认值一致性校验。
