# STATUS — scix-skill-lint

## 目标

面向玻尔·科学空间（Bohrium / SciX）本地 Skill 作者的上云前质量工具与可安装 Skill：离线只读体检 8 个维度、输出 Markdown/JSON 报告与触发自测提示词，并生成 README 草稿与生态共建提交说明模板；同时作为公开 GitHub 作品（MIT）。

## 当前状态（2026-12-18）

- 核心 CLI：`scripts/skill_lint.py`（40 条规则，8 个维度，Markdown/JSON，`--out-dir`，`--fail-on error|warn|info|never`，`--no-run-help` / `--run-noargs` / `--run-tests` 开关）。
- 生成器：`scripts/skill_report.py`（`readme` / `submit` 子命令；默认写目标 Skill 的 `output/`，已有文件绝不覆盖，自动另存 `xxx.1.md`）。
- Skill 入口：`SKILL.md`（frontmatter 仅 `name` + 单行 `description`，含触发/不触发边界）；规则文档 `references/rules.md`；`LICENSE`（MIT）；`.gitignore`；`.wsproject`（`keep_in_root: ["SKILL.md"]`）。
- 测试：`tests/test_skill_lint.py` + `tests/test_skill_report.py`，共 **38 项 unittest 全绿**（`py -3 -B -m unittest discover -s tests`）；覆盖正常 Skill 零 error、缺 SKILL.md/缺 frontmatter/缺 description/YAML 解析失败、多余字段、非 kebab-case、bohrium- 前缀、目录名不一致、description 过长/多行、引用路径不存在、硬编码绝对路径、py 语法错误、凭据/邮箱/手机号扫描与隐藏、缺触发与边界描述、非标准库与 requirements、未指定 UTF-8、未知脚本不默认执行、--run-noargs 开关、云包大文件/不应上传目录/ZIP 上限、触发提示词、YAML 退化解析、规则表与文档一致性、自检零 error、`--json` 结构、`--out-dir` 文件、退出码与 `--fail-on`、缺目录退出码 2、README 不覆盖已有文件、提交说明模板与占位符。
- 自检：error 0 / warn 1（`output/` 目录本身，属本地报告目录）/ info 2（yaml 可选依赖 + tests 发现）；报告在 `output/self-lint/`。
- 本机安装：`C:\Users\LENOVO\.bohrium\skills\scix-skill-lint\`，只含 `SKILL.md`、`scripts/skill_lint.py`、`scripts/skill_report.py`、`references/rules.md`；逐文件 sha256 与工作副本一致。未触碰 `.bohrium/skills/` 下其他目录。
- GitHub：已推送至公开仓库 `https://github.com/shen1950/scix-skill-lint`（`main` 分支，MIT），通过 GitHub API 创建仓库（`shen1950` 身份）并走 SSH push；token 未落盘、未进日志。
- 玻尔云端：已发布为 Skill `scix-skill-lint`（skillId `2590`，versionId `skillver_Im4brpSnnGcu6Bv8NlQ0Mase`，v1.0.0，visibility 已设 public；`scixVisible=false` 待平台审核/人工开启），详见 `output/cloud-publish/release-record.md`。

## 真实只读体检：4 个已有 Skill

报告：`output/lint-of-existing-skills/`（每个 Skill 一份 `.lint.md` + `.lint.json`，另有 `summary.md` / `summary.json`）。4 个 Skill 体检前后 `git status --short` 均为空，未修改任何旧 Skill。

| Skill | error | warn | info | 上云包估算（ZIP） |
|---|---|---|---|---|
| bohrium-photon-guard | 0 | 6 | 2 | 25.1 KiB |
| motor-test-diagnostics | 0 | 10 | 3 | 319.5 KiB |
| citation-audit | 0 | 10 | 2 | 55.4 KiB |
| experiment-repro-audit | 0 | 2 | 1 | 50.0 KiB |

主要发现（上云前要处理的点）：

- **共性（4 个都有）**：根目录存在 `.git`、`_scratch/`（以及部分 `output/`、`__pycache__/`）→ `CLOUD003` warn：打包上云前必须复制到暂存目录并剔除这些目录；脚本均能编译、带 argparse 的脚本 `--help` 全部返回 0；无凭据/密钥命中（error 0）。
- **bohrium-photon-guard**：`NAME003` warn —— name 占官方 `bohrium-` 前缀，上云前应改名（手册建议 `scix-photon-guard`）；`README.md`/`STATUS.md` 含本机绝对用户路径（`SEC004`）；`_bohrium_common.py` 为库模块（`PY003` info）；有 tests（`TEST001`，默认未执行）。
- **motor-test-diagnostics**：`STATUS.md` 含本机绝对用户路径（`SEC004` ×3）与**真实个人邮箱**（`SEC002` ×2，发布前建议从 STATUS 剔除或脱敏）；`_scratch/`、`output/`、`scripts/__pycache__`、`tests/__pycache__` 需打包前清理（`CLOUD003`）；`dsp_core.py` 对 `numpy` 为 try/except 可选导入（`PORT003` info）。
- **citation-audit**：`README.md`/`STATUS.md` 含本机绝对用户路径（`SEC004`）；多处 `__pycache__` 需清理（`CLOUD003`）；`verify_refs.py` 对 `docx` 为可选导入（`PORT003` info）；`example.com` 占位邮箱已按白名单不报。
- **experiment-repro-audit**：仅 `.git` 与 `_scratch/` 的 `CLOUD003` warn；脚本检查与 frontmatter/描述全部通过，状态最干净。
- **特别注意**：4 个 Skill 的 SKILL.md frontmatter 均合法（name/description 合规、描述含触发与不触发边界、引用路径均存在），上云前主要要做的是「改名（photon-guard）+ 清理暂存包 + 处理 STATUS/README 中的本机路径与个人邮箱 + 顺手删 `__pycache__`」。

## 玻尔云端发布（已完成）

- 云端名称 `scix-skill-lint`；skillId `2590`；versionId `skillver_Im4brpSnnGcu6Bv8NlQ0Mase`；v1.0.0；publishedAt `2026-12-17T19:14:48.389Z`；checksum `eeb997d364fc06d3a5c6c56f006d75bc80593e5ae67c11f723d3cf43e1fb2164`。
- 暂存包：`_scratch/cloud-stage/scix-skill-lint.zip`（39,185 字节，单层目录，仅 SKILL.md + scripts/ + references/）；暂存包体检 `output/cloud-publish/stage-lint/`：**error 0 / warn 0 / info 1**。
- 链路：查重（list/search 无同名）→ preflight（stagingId `ebf5eafc-9e0f-4505-a166-efed819181ac`，无冲突）→ commit create（draftRevision 1）→ draft get → publish-check（publishable=true，五项全 passed）→ draft publish → visibility private（ok）→ visibility public（ok）。
- 回读：detail `stableSkillId=2590`、`versioningState=ready`、`scixVisible=false`、`certified=false`；versions list 1 条 v1。
- 回执与详情：`output/cloud-publish/receipts/`（01-preflight … 10-versions）与 `output/cloud-publish/release-record.md`；未输出或落盘任何凭据。
- 待办：`scixVisible=false`（科学空间展示开关，`certified=false`，需平台审核或网页端手动开启）；云端页面链接待网页端核对。

## 已知限制（如实）

- `TRIG001`/`TRIG002` 只是关键词启发式，不是模型调用；自测提示词为机械模板，触发效果需在真实会话验证。
- 只读离线，不登录/不调用 `bohr`、不启浏览器、不上传；不能替代云端 `publish-check` 与同名冲突检查。
- 默认不执行未知脚本/测试：`--help` 仅对同时有 argparse + `__main__` 守卫的 Python 脚本以 `-B` 子进程运行（15s 超时，仍可能有导入期副作用，可 `--no-run-help`）；无参数直跑与 tests 需显式 `--run-noargs` / `--run-tests`。
- ZIP 体积为内存 deflate 估算（排除 `.git`/`__pycache__`/`_scratch`/`output`/`.ws*`/`*.pyc`），实际以 `bohr skills preflight` 为准；ZIP 内布局（单层目录 `scix-skill-lint/`）已于 2026-12-18 实测通过 preflight 与 publish-check（fileCount 3、checkedTotalBytes 107978，SKILL.md 作为 skillContent 单独校验 passed）。
- 凭据/隐私/绝对路径扫描跳过 `output/`、`_scratch/`、`.git/`、`__pycache__/` 与 >2MiB 文件；`LICENSE` 不扫邮箱；占位域名 example.com/org/net 不报；模式有限，可能漏检或需人工确认误报；Windows 盘符路径要求已知用户目录段或至少两级路径段（避免把源码里的 `f:\n` 转义当路径）。
- 无 PyYAML 时使用最小顶层标量解析器，复杂 YAML 可能误报 `FM003`。

## 已知坑

- 对已有 Skill 跑 `--help` 时若不禁止写字节码会在 `scripts/__pycache__` 落地文件：本工具子进程强制 `-B` + `PYTHONDONTWRITEBYTECODE=1`，`skill_report.py` 也在 import 前置 `sys.dont_write_bytecode = True`。
- Windows 控制台中文乱码只是终端编码显示问题，报告文件为 UTF-8；脚本入口已 `reconfigure(encoding="utf-8")`。

## GitHub 推送（已完成）

- 仓库：`https://github.com/shen1950/scix-skill-lint`（public，MIT，`main` 分支）
- 远程：`origin = git@github.com:shen1950/scix-skill-lint.git`
- 方式：用户在本对话确认后，先用系统凭据管理器里的 GitHub token 通过 API 验证身份（`shen1950`）并创建公开仓库，再用 SSH 推送；token 仅在内存使用，未写入任何文件或日志。

## 下一步建议

1. 用本工具给 4 个旧 Skill 做上云暂存：`bohrium-photon-guard → scix-photon-guard`（改 SKILL.md `name` 与正文称呼），其余三个保留原名；复制到暂存目录后剔除 `.git`/`_scratch`/`output`/`__pycache__`、处理 STATUS/README 里的本机路径与个人邮箱，再跑 `skill_lint.py` 确认 error 0 与关键 warn 清零 → 打 ZIP → `bohr skills preflight/commit/publish`（private）。
2. 用 `python scripts/skill_report.py readme/submit` 为每个上云 Skill 生成 README 草稿与共建提交说明。
