# scix-skill-lint — 玻尔 Skill 体检 / 发布助手

面向玻尔·科学空间（Bohrium / SciX）本地 Skill 作者的上云前质量工具：离线、只读、只用 Python 标准库，体检 8 个维度、输出 Markdown + JSON 报告，并生成 README 草稿与生态共建提交说明模板。

- 本仓库同时是一个可直接安装到玻尔客户端的 Skill：`SKILL.md` 在仓库根，`scripts/`、`references/` 随包。
- 仓库地址：`https://github.com/shen1950/scix-skill-lint`（MIT，公开）。
- 只依赖 Python 3 标准库；装有 PyYAML 时用它解析 frontmatter，否则自动退化为内置最小解析器。
- 不联网、不启动浏览器、不修改被体检的 Skill 目录。

## 为什么要它

玻尔插件/Skill 生态目前官方公开条目很少，作者上云前要自己对照发布手册逐项核对（frontmatter、kebab-case、避开官方 `bohrium-` 前缀、ZIP ≤ 20 MiB、打包前剔除 `.git`/`__pycache__`/`output`/`_scratch` 等）。本工具把这些检查收敛成一条命令，并把结果落到统一的规则 ID（如 `NAME003`、`CLOUD001`、`SEC001`），方便作者修、也方便后续批次批量治理。

## 安装

**本地使用（推荐）**

```bash
# 1) 复制到本地 skills 目录（只带 SKILL.md、scripts、references 即可）
cp -r scix-skill-lint ~/.bohrium/skills/scix-skill-lint

# 2) 直接运行脚本，不依赖安装
py -3 scix-skill-lint/scripts/skill_lint.py <目标Skill目录>
```

**作为玻尔云端 Skill（作者自行发布时）**

```bash
cd scix-skill-lint
py -3 -m zipfile -c ../scix-skill-lint.zip SKILL.md scripts references
bohr skills preflight --file ../scix-skill-lint.zip
bohr skills commit --staging-id <staging-id> --action create
bohr skills draft get <skill-id>
bohr skills draft publish-check <skill-id> --expected-revision <N>
bohr skills draft publish <skill-id> --expected-revision <N>
bohr skills visibility scix-skill-lint --visibility private
```

## 快速开始

```bash
# 体检单个 Skill（Markdown 打印到标准输出；有 error 退出码 1）
py -3 scripts/skill_lint.py <skill_dir>

# 批量体检并落盘
py -3 scripts/skill_lint.py <dir1> <dir2> <dir3> --out-dir output/reports

# 只写 JSON；调整失败阈值
py -3 scripts/skill_lint.py <skill_dir> --json output/report.json --fail-on warn

# 生成 README 草稿（默认写到 <skill>/output/README.draft.md，不覆盖已有文件）
py -3 scripts/skill_report.py readme --skill <skill_dir> --author <作者名>

# 生成玻尔生态共建提交说明模板
py -3 scripts/skill_report.py submit --skill <skill_dir> --author <作者名>
```

### 参数

`skill_lint.py`：

| 参数 | 说明 |
|---|---|
| `skills`（位置参数） | 1..N 个 Skill 目录 |
| `--json PATH` | 写完整结构化 JSON |
| `--out-dir DIR` | 写 `<dir>.lint.md`、`<dir>.lint.json`，以及 `summary.md`、`summary.json` |
| `--fail-on error\|warn\|info\|never` | 退出码阈值，默认 `error` |
| `--no-run-help` | 不运行带 argparse 的 Python 脚本 `--help` |
| `--run-noargs` | 显式允许无参数直跑 Python 脚本（默认不执行） |
| `--run-tests` | 显式运行 `tests/` 的 unittest discover（默认只提示） |
| `--quiet` | 不向 stdout 打印 Markdown |

`skill_report.py`：`readme` / `submit` 两个子命令，均支持 `--skill`、`--out`、`--author`；`submit` 另有 `--bohrium-link`、`--github-link`。输出文件已存在时永不覆盖，自动改名为 `xxx.1.md`、`xxx.2.md`…并打印实际路径。

## 体检维度（40 条规则）

1. **frontmatter**（`FM001`–`FM012`）：YAML 可解析、name/description 必填与类型、规范外字段、单行/长度/信息量、正文行数。
2. **命名**（`NAME001`–`NAME004`）：kebab-case、目录名一致、`bohrium-` 前缀、长度上限。
3. **相对路径**（`PATH001`–`PATH002`）：`SKILL.md` 引用的 `scripts/`、`references/`、`assets/` 是否存在；脚本硬编码绝对路径。
4. **脚本**（`PY001`–`PY004`、`TEST001`–`TEST002`）：内存编译查语法、带 CLI 的脚本跑 `--help`、测试提示与可选运行、可选无参数直跑。
5. **触发 / 非触发**（`TRIG001`–`TRIG002`）：description 关键词启发式，并生成「应触发 / 不应触发 / 边界」自测提示词模板。
6. **可移植性**（`PORT001`–`PORT007`）：第三方依赖（含可选依赖与 requirements）、反斜杠路径、平台专属调用、UTF-8 编码风险、`SKILL.md` 本机路径。
7. **玻尔云端发布兼容**（`CLOUD001`–`CLOUD003`）：ZIP ≤ 20 MiB、单文件 > 1 MiB、目录残留 `.git`/`__pycache__`/`output`/`_scratch`。
8. **凭据 / 隐私**（`SEC001`–`SEC004`）：常见密钥/令牌/Cookie/私钥块（error）、邮箱/手机号（warn）、其他文本绝对用户路径（warn）。只报位置，不打印命中内容。

逐条规则的严重度、依据与修复建议见 [references/rules.md](references/rules.md)。

## 输出与退出码

- 严重度：`error`（阻断上云）/ `warn`（建议处理或人工确认）/ `info`（提示）。
- 退出码：有 `>= --fail-on` 阈值的 finding 返回 `1`，否则 `0`；参数或目录错误返回 `2`。
- 报告包含汇总表、逐 Skill 发现表（严重度/规则/位置/问题/修复建议）、触发自测提示词、脚本检查表；JSON 结构见 `references/rules.md` 末尾。

## 项目结构

```
scix-skill-lint/
├── SKILL.md                  # 玻尔 Skill 入口（frontmatter：name + description）
├── scripts/
│   ├── skill_lint.py         # 核心体检 CLI
│   └── skill_report.py       # README / 提交说明生成器
├── references/
│   └── rules.md              # 40 条规则表 + 判定口径 + JSON 结构
├── tests/
│   ├── test_skill_lint.py
│   └── test_skill_report.py
└── output/
    └── lint-of-existing-skills/   # 真实只读体检 4 个已有 Skill 的报告
```

## 测试

```bash
py -3 -m unittest discover -s tests -v
```

测试用 `tempfile` 合成夹具 Skill，覆盖正常 Skill 零 error、frontmatter/命名/路径/脚本语法/硬编码路径/凭据扫描/触发描述、`--json` 结构、退出码与 `--fail-on`、README 不覆盖已有文件、提交说明生成等；不联网、不启浏览器。

## 已知限制

- **启发式而非模型调用**：触发/非触发检查只是关键词匹配；自测提示词是机械模板，需在真实会话里验证触发效果。
- **只读离线**：不登录、不调用 `bohr` 命令、不上传，不能替代云端 `publish-check` 与同名冲突检查。
- **不自动执行未知行为**：无参数直跑与测试运行都需要显式开关；`--help` 只对同时具备 argparse 与 `__main__` 守卫的 Python 脚本运行，仍可能触发导入期副作用，可用 `--no-run-help` 关闭。
- **体积为估算**：ZIP 大小由内存 deflate 计算并排除 `.git`、`__pycache__`、`_scratch`、`output` 等，实际以 `bohr skills preflight` 为准。
- **扫描边界**：凭据/隐私/路径扫描跳过 `output/`、`_scratch/`、`.git/`、`__pycache__/` 与 >2 MiB 文件；`LICENSE` 不扫邮箱；模式有限，可能漏检或需人工确认误报。
- **YAML 回退**：无 PyYAML 时使用最小解析器，复杂 YAML 可能误报 `FM003`。
- **未验证项**：未实测 `bohr skills preflight` 对 ZIP 内部布局（SKILL.md 在根目录还是单层文件夹）的要求，发布前请按平台回执确认。

## 许可

MIT，见 [LICENSE](LICENSE)。
