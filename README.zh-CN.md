<p align="center">
  <img src="assets/banner.svg" alt="Agent Memory System：三层八库、受治理写入、混合召回" width="100%">
</p>

# 三层八库 · Agent 记忆系统（3L8L）

[![CI](https://github.com/mozunking/aiagent-memory-system/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mozunking/aiagent-memory-system/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](pyproject.toml)
[![Version 0.3.0](https://img.shields.io/badge/version-0.3.0-blue.svg)](CHANGELOG.md)
[![Docs: CC BY 4.0](https://img.shields.io/badge/docs-CC_BY_4.0-blue.svg)](https://creativecommons.org/licenses/by/4.0/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[English](README.md) | **简体中文**

**给 AI Agent 用的本地优先、可审计记忆系统：三层八库、受治理的写入、离线混合召回。**

多数记忆项目回答「东西存在哪儿」；3L8L 还回答「什么能被改、谁能改、怎么证明检查还有效」。
全部是 Markdown、一个 JSON 配置、一份只追加的账本，以及一个零第三方依赖的 Python CLI。

```bash
agentmem init ./my-memory
agentmem search "cache lockfile" --explain
agentmem audit --strict
```

## 为什么还需要一个记忆项目

Agent 周一很好用，周二就把约定忘了。加长上下文有帮助，但解决不了**记忆治理**：

- 猜出来的东西变成「事实」，还被自信地重复。
- 过时偏好在库里躺着，因为没人记录它上次核实是哪天。
- 规则文件长到 800 行；「保持简短」只是建议，没有检查。
- 检查脚本能写自己的证据文件，绿灯就没有意义。
- 自动摘要最先删掉失败过的路径——而那正是防止重蹈覆辙的部分。

3L8L 把写入边界和审计闸门做成可执行的东西。默认召回是确定性的、离线的；设计借鉴了
高星记忆项目的成熟机制（见[高星仓库观察](docs/05-landscape.md)），但不要求向量库或 API Key。

<p align="center">
  <img src="assets/architecture.svg" alt="三层八库与治理闸门" width="96%">
</p>

## 不同之处

| 维度 | 3L8L |
|---|---|
| **写入边界** | Agent 追加 `experience`/`projects`；`knowledge`、`memory` 与规则须人工批准 |
| **时间事实** | 旧事实用 `valid_to` + `superseded_by` 标记被取代，历史从不被静默覆盖 |
| **硬预算** | `AGENTS.md` ≤147 行 / 43 KB，`MEMORY.md` ≤48 行，`audit` 与 CI 强制 |
| **机械闸门** | 缺来源、断链、漏登记、类型错、过期事实、凭据形状字符串 |
| **混合召回** | 字段加权 BM25 + 中文二元组 + 时效/置信度 + 一跳图扩展 |
| **可解释命中** | 每条命中给出命中词与图来源，支持 `--json` 接 Agent |
| **本地优先** | Markdown 库 + 标准库 Python；不联网、不采集遥测、不依赖托管服务 |
| **检查有反例** | CI 同时跑「干净库通过」与「注入违规必须失败」（`scripts/smoke.sh`） |

## 快速开始

需要 Python 3.10+，无其他依赖。

```bash
git clone https://github.com/mozunking/aiagent-memory-system.git
cd aiagent-memory-system
python3 -m pip install -e .

agentmem init ./my-memory --assistant-name "Atlas" --user-name "You"
cd my-memory

# 快速捕获（先不纠结 schema）
agentmem capture --text "Release checklist: audit, smoke, tag." --source session
agentmem promote INBOX-0001 --to experience

# 受治理写入：knowledge 必须显式批准
agentmem add knowledge --title "Cache key rule" \
  --body "Include the lockfile hash in the CI cache key." \
  --tags ci --source handbook --approve

agentmem search "cache key" --explain
agentmem audit --strict
```

不想安装时，在仓库根目录用 `PYTHONPATH=. python3 -m agentmem ...` 运行。

### 试试自带示例库

```console
$ agentmem -C examples/vault audit --strict
Audit: 9 entries · 0 error(s) · 0 warning(s) · PASS (strict)

$ agentmem -C examples/vault search "cache lockfile" --explain
1. [KB-0002] 6.297  CI cache key includes lockfile hash
   sediment/knowledge/KB-0002-ci-cache-key-includes-lockfile-hash.md
   bm25:cache,lockfile | graph<-EXP-0001,SKL-0001
   Current rule: hash the lockfile in the cache key.
2. [EXP-0001] 3.694  Cache miss after dependency bump
   bm25:cache | graph<-KB-0002
   Stale dependency tree restored because the cache key ignored the lockfile.
```

示例库里有一条被取代的事实（`KB-0001`）指向替代条目（`KB-0002`）。默认召回不返回旧事实，
`search --all` 仍可查历史。

## 模型：三层八库

| 层 | 库 | 记忆类型 | 写权限 | 放什么 |
|---|---|---|---|---|
| 纪律层 | `discipline` | 规则 | 人工改 `AGENTS.md` | 硬约束、预算、变更记录 |
| 沉淀层 | `knowledge` | 语义 | 人工批准 | 已核实的事实、值、版本 |
| 沉淀层 | `memory` | 画像 + 常驻 | 人工批准 | 身份、用户偏好、常驻 `MEMORY.md` |
| 沉淀层 | `experience` | 情景 | Agent 可追加 | 带日期的事件、失败、决策 |
| 沉淀层 | `projects` | 工作记忆 | Agent 可追加 | 目标、状态、未完成项 |
| 能力层 | `experts` | 角色 | 草稿 | 专家角色卡 |
| 能力层 | `skills` | 程序 | 草稿 | 可重放流程、清单 |
| 能力层 | `plugins` | 工具记录 | 审计后记录 | 外部工具、版本、许可 |

布局与设计原因见 [docs/01-architecture.md](docs/01-architecture.md)；记忆类型映射见
[docs/04-memory-types.md](docs/04-memory-types.md)。

<p align="center">
  <img src="assets/lifecycle.svg" alt="记忆生命周期：捕获、分诊、受治理写入、链接、召回、审计、蒸馏" width="96%">
</p>

## 从高星仓库学到了什么

2026-12-17 读了下列项目的公开设计与 README（实时星数见 [docs/05-landscape.md](docs/05-landscape.md)）。
只借鉴机制，不复制代码。

| 项目 | 学到的机制 | 3L8L 采纳 |
|---|---|---|
| [mem0](https://github.com/mem0ai/mem0) | 只追加累积、多信号召回、时间推理 | 追加式记忆；BM25 + 标签 + 标题 + 图信号；带日期事实 |
| [Graphiti / Zep](https://github.com/getzep/graphiti) | 双时间上下文图，作废不删除，episode 溯源 | `valid_from/valid_to`、`superseded_by`、每条有 `source` |
| [Cognee](https://github.com/topoteretes/cognee) | 会话记忆 vs 永久记忆；remember/recall/improve/forget | `inbox/` 捕获、显式 `promote`、审计与备份闭环 |
| [MemOS](https://github.com/MemTensor/MemOS) | 统一记忆 API、MemCube、反馈纠正 | 一个 CLI、按库命名空间、只追加账本 |
| [A-MEM](https://github.com/agiresearch/A-mem) | 卡片盒笔记属性、自动链接、记忆演化 | 结构化 frontmatter、`links`、图感知召回 |
| [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) | 联想式多跳图检索 | 一跳图加权 + 图导出 |
| [LangMem](https://github.com/langchain-ai/langmem) | 语义/情景/程序记忆；热路径工具 + 后台整合 | 记忆类型映射；捕获便宜、晋升显式 |
| [Letta / MemGPT](https://github.com/letta-ai/letta) | 常驻核心 + 归档记忆分层 | `MEMORY.md` 核心（≤48 行）+ 八个可检索库 |
| [GraphRAG](https://github.com/microsoft/graphrag) | 实体/关系图与社区摘要 | 链接图与节点度可见 |
| [anthropics/skills](https://github.com/anthropics/skills) | 技能是带 `SKILL.md` 的目录 | 程序记忆库格式 |

真正的增量不是新的相似度函数，而是**把治理做成可执行层**：硬预算、人工晋升闸、
取代而非覆盖、账本、审计，以及能证明闸门会失败的测试。详见
[docs/02-write-governance.md](docs/02-write-governance.md)。

<p align="center">
  <img src="assets/recall.svg" alt="混合召回流水线" width="96%">
</p>

## 命令一览

| 命令 | 用途 |
|---|---|
| `agentmem init <dir>` | 建三层八库布局：索引、规则文件、常驻核心、配置 |
| `agentmem capture` / `promote` | 快速收件箱捕获，再经治理晋升 |
| `agentmem add <library>` | 受治理写入（knowledge/memory 需 `--approve`） |
| `agentmem search "<query>" [-k N] [--lib L] [--all] [--json] [--explain]` | 混合召回 |
| `agentmem supersede OLD ...` | 新建替代条目，把旧条目置为 superseded 并写 `valid_to` |
| `agentmem eval queries.json` | 召回评估：recall@k / MRR 与逐条通过判定 |
| `agentmem verify backup.tar.gz` | 校验 sha256 sidecar、tar 安全路径与库结构 |
| `agentmem audit [--strict] [--json]` | 预算、schema、链接、索引、凭据、过期检查 |
| `agentmem graph [--format mermaid\|dot\|json]` | 导出记忆链接图 |
| `agentmem stats` / `list` | 统计与条目列表 |
| `agentmem backup --out file.tar.gz` | 生成带 sha256 的可校验备份 |
| `agentmem doctor` | 快速健康摘要 |

## 审计检查什么

- **预算**：`discipline/AGENTS.md` 行数/字节；`MEMORY.md` 行数。
- **来源**：`source`、`created`、`last_verified`、`confidence`、`valid_from` 必填。
- **结构**：类型与库匹配；ID 唯一且与文件名对应；日期格式合法。
- **历史**：被取代条目必须有 `valid_to` 与可解析的 `superseded_by`。
- **链接与索引**：frontmatter 链接、Markdown 相对链接、`INDEX.md` 登记。
- **卫生**：凭据形状字符串（错误）、`last_verified` 过期（警告）、本机绝对路径（警告）。
  扫描范围覆盖规则文件、登记条目、常驻核心文件与待分拣的 inbox 捕获。

`agentmem audit --strict` 会把警告也当失败。CI 还在干净示例库与注入违规两侧都跑。

## 文档地图

| 文档 | 什么时候读 |
|---|---|
| [架构](docs/01-architecture.md) | 想看布局与设计理由 |
| [写入治理](docs/02-write-governance.md) | 要加库、加规则或加闸门 |
| [混合召回](docs/03-recall.md) | 要调检索或看懂分数 |
| [记忆类型](docs/04-memory-types.md) | 不确定一条记忆该进哪个库 |
| [高星仓库观察](docs/05-landscape.md) | 想看带日期的项目研究 |
| [实例](docs/06-example.md) | 想看真实命令输出 |
| [路线图](ROADMAP.md) | 想贡献或看非目标 |
| [借鉴说明](ATTRIBUTION.md) | 想知道哪些是借来的 |

## 适合谁

- 长期运行 Agent、受够了反复重教的开发者。
- `AGENTS.md` / `CLAUDE.md` 越写越长的团队，需要硬预算。
- 需要回答「Agent 为什么相信这件事」并留下审计轨迹的人。
- 想要小而可复现、不要向量库的记忆基线的研究者。

**不适合**：想要开箱即用托管记忆服务的人——用 [mem0](https://github.com/mem0ai/mem0)
或 [Graphiti](https://github.com/getzep/graphiti)。3L8L 是可以放在它们旁边的治理与离线召回层。

## 验证口径

- 58 个单元测试，CI 矩阵覆盖 Python 3.10–3.13。
- 不宣称跨系统准确率基准；自带示例库配 9 条确定性评估查询（recall@5=1.000、MRR=1.000），CI 当回归闸跑。
- v0.1 召回是词法 + 图；向量后端与基准测试在[路线图](ROADMAP.md)里。

## 贡献与许可

欢迎 Issue 与 PR：先读 [CONTRIBUTING.md](CONTRIBUTING.md) 与
[行为准则](CODE_OF_CONDUCT.md)；安全报告按 [SECURITY.md](SECURITY.md)。

代码采用 [MIT](LICENSE)，文档采用 CC BY 4.0。如果这个项目帮你省了时间，点个 Star 能让更多人找到它。
