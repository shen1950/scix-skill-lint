---
name: scix-skill-lint
description: "玻尔·科学空间（Bohrium / SciX）本地 Skill 上云前体检与发布助手：检查 frontmatter、命名（kebab-case、bohrium- 前缀、目录名一致）、相对路径、脚本语法与 --help、触发/非触发描述、可移植性与第三方依赖、ZIP 体积与凭据/隐私泄露，输出 Markdown/JSON 体检报告与应触发/不应触发/边界自测提示词，并可生成 README 草稿与生态共建提交说明模板。当用户说「体检这个 Skill」「上云前检查」「发布前检查 SKILL.md」「生成 Skill README」「写玻尔共建提交说明」「查 Skill 能不能发布」时使用。不用于实际执行 bohr skills 发布或登录命令、不修改 Skill 业务逻辑或修复代码、不做 Skill 内容质量评审或学术审稿，也不用于检查非 Skill 目录的普通代码仓库。"
---

# 玻尔 Skill 体检 / 发布助手（scix-skill-lint）

面向玻尔生态所有本地 Skill 作者的质量工具：在上云发布前做一次离线、只读、可复现的体检，并把发现整理成可交付的 README 草稿与生态共建提交说明模板。全程不联网、不启动浏览器、不修改被体检目录。

## 何时使用 / 不适用

- **使用**：准备把本地 Skill 发布到玻尔·科学空间前；Skill 改了 `SKILL.md`/`scripts/` 想回归检查；需要给 Skill 补 README 或填写“玻尔生态共建”提交说明；批量盘点多个 Skill 的 error/warn。
- **不适用**：实际执行 `bohr skills` 发布、登录、可见性切换（本 Skill 不出网）；替作者改业务代码或代写 Skill 内容；评审 Skill 的领域质量；体检非 Skill 的普通代码仓库。

## 工作流

1. **体检**：对 1..N 个 Skill 目录跑核心 CLI，生成 Markdown 报告（可加 `--json` / `--out-dir` 落盘）。
2. **读报告**：先看 `error`（阻断上云，如缺 frontmatter、非 kebab-case、引用路径不存在、脚本语法错误、疑似凭据、ZIP 超 20 MiB），再看 `warn`（上云前建议改，如 `bohrium-` 前缀、缺不触发边界、硬编码绝对路径、超大单文件、目录含 `.git/__pycache__/output/_scratch`）。
3. **修复**：按每条 finding 的“位置（文件:行）+ 修复建议”改进。若在改本机 skills 目录，先在暂存目录改，不要破坏原件。
4. **重新体检**：修完重跑，确认目标 error 清零；用报告里的“触发自测提示词”人工验证 description 是否写清触发与边界。
5. **生成发布材料**：需要时用生成器产出 README 草稿与生态共建提交说明模板（默认写到被体检 Skill 的 `output/` 下，已有 README 不覆盖，自动另存带序号文件）。

## 常用命令

```bash
# 1) 单个 Skill 体检（Markdown 打印到终端；有 error 退出码 1）
py -3 <skill-dir>/scripts/skill_lint.py <目标Skill目录>

# 2) 批量体检并落盘：每个 Skill 一份 .lint.md/.lint.json + summary.md/summary.json
py -3 <skill-dir>/scripts/skill_lint.py <目录1> <目录2> <目录3> --out-dir output/reports

# 3) 只写结构化 JSON；只有 warn 也想判失败（默认 --fail-on error）
py -3 <skill-dir>/scripts/skill_lint.py <目标Skill目录> --json output/report.json --fail-on warn

# 4) 生成 README 草稿（默认 <目标Skill>/output/README.draft.md，不覆盖已有文件）
py -3 <skill-dir>/scripts/skill_report.py readme --skill <目标Skill目录> --author <作者名>

# 5) 生成生态共建提交说明模板（默认 <目标Skill>/output/submission-draft.md）
py -3 <skill-dir>/scripts/skill_report.py submit --skill <目标Skill目录> --author <作者名>
```

上表 `<skill-dir>` 指本 Skill 所在目录；`<目标Skill目录>` 指待体检的 Skill。

## 体检维度（规则表见 references/rules.md）

1. **frontmatter**（FM）：YAML 可解析、name/description 必填且类型正确、规范外字段（warn）、description 单行/长度/信息量、正文行数。
2. **命名**（NAME）：kebab-case、目录名与 name 一致、`bohrium-` 官方前缀、长度上限。
3. **相对路径**（PATH）：`SKILL.md` 引用的 `scripts/`、`references/`、`assets/` 路径是否存在；脚本内硬编码绝对路径。
4. **脚本**（PY/TEST）：内存 `compile` 查语法错误（不落字节码）；对带 argparse 与 `__main__` 的脚本以 `-B` 子进程跑 `--help`；`tests/` 只提示自测命令，默认不执行；`--run-tests` 才运行 unittest discover；`--run-noargs` 才允许无参数直跑未知脚本。
5. **触发 / 非触发**（TRIG）：description 是否含触发场景与不触发边界的关键词（启发式，非模型调用）；并按 description 生成「应触发 / 不应触发 / 边界」三组自测提示词写入报告。
6. **可移植性**（PORT）：非标准库依赖扫描（可识别 try/except 可选依赖、requirements.txt）、Windows 反斜杠路径、平台专属调用、未显式 UTF-8 的文本 I/O 与中文输出、`SKILL.md` 本机绝对路径。
7. **玻尔云端发布兼容**（CLOUD）：预计上云 ZIP 体积（剔除 `.git`、`__pycache__`、`_scratch`、`output` 等后压缩估算，超 20 MiB 为 error）、单文件 >1 MiB、目录是否残留不应上传内容。
8. **凭据 / 隐私**（SEC）：`sk-`/`ghp_`/`AKIA`/`xox*`/Bearer/Cookie/私钥块/密钥赋值（error）、邮箱与手机号（warn）、其他文本中的绝对用户路径（warn）。只报位置，绝不打印命中内容。

## 输出解读

- 严重度：`error` 阻断上云必须修；`warn` 建议上云前处理；`info` 提示与启发式记录，可保留。
- 退出码：存在 `>= --fail-on` 阈值的 finding 返回 1，否则 0；`--fail-on` 取 `error|warn|info|never`，默认 `error`（只有 warn 时退出码 0）。
- 报告结构：汇总表 → 每个 Skill 的发现表（严重度/规则 ID/位置/问题/修复建议）→ 触发自测提示词 → 脚本检查表。
- `--json` / `--out-dir`: JSON 含 `summary`（errors/warns/infos/verdict）与每个 Skill 的 `findings`、`package`、`test_prompts`、`scripts`。

## 限制（如实说明）

- **启发式，不是模型调用**：TRIG001/TRIG002 只是关键词判断；触发自测提示词是模板，是否真触发要在实际 Agent 会话里验证。
- **只读离线**：不登录、不调用 `bohr` 命令、不启动浏览器、不上传；不能替代云端 `publish-check`（云端同名冲突与最终校验仍以 `bohr skills` 回执为准）。
- **不执行未知行为**：默认不跑无参数脚本与 tests；`--help` 只对同时具备 argparse 与 `__main__` 守卫的 Python 脚本运行（超时 15 秒、`-B` 不写字节码）；仍可能触发脚本导入期副作用，遇到可疑脚本请加 `--no-run-help`。
- **体积为估算**：ZIP 大小由内存 deflate 计算，排除 `.git`、`__pycache__`、`_scratch`、`output`、`.wsbaseline.json`、`.wsproject`、`*.pyc`；实际云端打包布局以 `bohr skills preflight` 为准。
- **扫描范围**：凭据/隐私/绝对路径扫描跳过 `output/`、`_scratch/`、`.git/`、`__pycache__/` 与 >2 MiB 文件；`LICENSE` 不扫邮箱；密钥模式有限，可能漏检也可能有误报，命中后请人工确认。
- **YAML**：优先 PyYAML；缺失时退化为仅支持顶层标量/单行引号的最小解析器，复杂 YAML 可能报 FM003 误判，此时安装 PyYAML 或简化 frontmatter。
- **依赖与端口**：本工具只用 Python 3 标准库（PyYAML 为可选增强），不依赖第三方包与网络。

## 参考

- 规则表与判定口径（每个规则 ID 的含义、严重度、依据、修复建议）：`references/rules.md`
- 云端发布检查项来源：工作区 `projects/01-agent-tooling/bohrium-publish-pipeline/output/publish-playbook.md`（SKILL.md frontmatter、kebab-case、避开 `bohrium-` 前缀、ZIP ≤20 MiB、打包前剔除 `.git`/`__pycache__`/`output`/`_scratch`）
