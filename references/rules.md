# scix-skill-lint 规则表与判定口径

本文件是 `scripts/skill_lint.py` 全部规则 ID 的说明，与脚本内 `RULES` 注册表一一对应（测试会校验一致性）。每条 finding 包含：规则 ID、严重度、位置（`文件:行`）、问题描述与修复建议。

## 严重度与退出码

| 严重度 | 含义 | 处理建议 |
|---|---|---|
| `error` | 阻断上云或必然失效（缺 frontmatter、命名非法、引用路径不存在、脚本语法错误、疑似凭据、ZIP 超 20 MiB 等） | 发布前必须修 |
| `warn` | 上云前建议处理或需人工确认（官方前缀、缺不触发边界、绝对路径、超大单文件、目录残留 `.git` 等） | 建议修或确认无误 |
| `info` | 提示与启发式记录（测试提示、可选依赖、编码建议等） | 可保留 |

- 退出码：存在严重度 `>= --fail-on` 阈值的 finding 返回 `1`，否则返回 `0`；`--fail-on` 取 `error|warn|info|never`，默认 `error`（即只有 warn/info 时退出码为 0）。
- 命令行参数错误或目标目录不存在返回 `2`。
- 结果确定性排序：按 `文件 → 行号 → 规则 ID → 消息` 排序。

## 规则总表

| 规则 ID | 严重度 | 分类 | 含义 | 依据 | 修复建议 |
|---|---|---|---|---|---|
| FM001 | error | frontmatter | 缺少 SKILL.md | skill-creator：每个 Skill 根目录必须有 SKILL.md | 新建 SKILL.md，含 --- frontmatter（name、description）与正文工作流 |
| FM002 | error | frontmatter | frontmatter 缺失或未闭合 | skill-creator 与云端 skill_md 校验要求 --- 包裹 | 用标准 --- ... --- 块包裹 frontmatter |
| FM003 | error | frontmatter | frontmatter 无法解析（YAML 语法错误或不是映射） | 云端发布要求 frontmatter 可解析；PyYAML 优先，缺失时内置简化解析器 | 修正 YAML 缩进/引号/冒号后重跑 |
| FM004 | error | frontmatter | 缺少 name 字段 | skill-creator 必填字段；玻尔 create/publish-check 要求 | 增加 name: <小写连字符名>，与目录名一致 |
| FM005 | error | frontmatter | 缺少 description 字段 | 自动触发与 bohr skills search 的主要依据 | 增加单行 description：做什么 + 何时触发 + 不触发边界 |
| FM006 | error | frontmatter | name/description 类型非法或为空 | skill-creator：两者必须是非空字符串 | 改为非空字符串；description 用双引号包裹避免 YAML 被冒号破坏 |
| FM007 | warn | frontmatter | frontmatter 含规范外字段 | skill-creator 可选字段仅 model / tools / when_to_use / argument-hint / arguments | 删除多余字段或移入正文；触发提示用 when_to_use |
| FM008 | warn | frontmatter | description 不是单行字符串 | skill-creator：description 必须单行（≤1024 字符） | 合并为一行并用双引号包裹 |
| FM009 | warn | frontmatter | description 过短、信息量不足（<30 字符） | 启发式：过短难以写清做什么/何时用/何时不用 | 补全能力、触发场景与不触发边界 |
| FM010 | error | frontmatter | description 超过 1024 字符 | skill-creator 上限 1024 字符 | 精简描述，细节移到正文或 references/ |
| FM011 | warn | frontmatter | SKILL.md 正文超过 500 行 | skill-creator 渐进披露：正文建议 <500 行 | 长篇内容拆到 references/，SKILL.md 留索引与工作流 |
| FM012 | info | frontmatter | SKILL.md 正文过短（<5 个非空行） | 启发式：可能缺少可执行工作流 | 确认正文含何时用、工作流、资源引用与失败处理（纯提示型可忽略） |
| NAME001 | error | naming | name 不符合 kebab-case | skill-creator 与 bohr skills create 要求小写+连字符 | 改为小写字母/数字/单连字符，不以连字符开头结尾、不出现连续连字符 |
| NAME002 | error | naming | 目录名与 frontmatter name 不一致 | skill-creator：目录名必须与 name 一致；本地扫描与云端命名以此绑定 | 重命名目录或修改 name 使二者一致 |
| NAME003 | warn | naming | name 占用官方 bohrium- 前缀 | 发布手册：官方公开 Skill 占用 bohrium-* 前缀，自建 Skill 应避开 | 上云前改为 scix-* 或自有前缀（在暂存目录改，别破坏本机原件） |
| NAME004 | error | naming | name 超过 64 字符 | 常见 Skill 规范：name 上限 64 字符 | 缩短为简短、动词导向的 kebab-case 名称 |
| PATH001 | error | paths | SKILL.md 引用的相对路径（scripts/、references/、assets/）不存在 | SKILL.md 中的资源路径相对 Skill 目录解析，必须真实存在 | 修正路径或补文件；占位示例写成带尖括号形式并注明需替换 |
| PATH002 | warn | paths | 脚本内硬编码绝对路径（盘符路径或用户主目录路径） | 换机、上云或他人安装后失效 | 改为相对脚本目录解析（如 Path(__file__).resolve().parent）或用参数/环境变量传入 |
| PY001 | error | scripts | Python 脚本语法错误 | 用内存 compile 等价 py_compile 检查，不写字节码 | 按报错行号修语法后重跑 |
| PY002 | warn | scripts | Python 脚本 --help 运行失败（仅带 argparse 与 __main__ 守卫的脚本） | CLI 脚本应安全响应 --help 且返回 0；以 -B 子进程运行避免写字节码 | 检查导入期副作用、依赖与 argparse 配置，确保 --help 返回 0 且不联网不写文件 |
| PY003 | info | scripts | 未发现 CLI 入口（缺 argparse 或缺 __main__ 守卫），跳过 --help | 不执行以避免误触副作用 | 供 Agent 调用的脚本建议加 argparse 与 __main__ 入口；库模块可忽略 |
| PY004 | info | scripts | 无参数直跑结果（仅显式 --run-noargs） | 观察默认行为与退出码；退出码含义由作者约定，不自动判错 | 退出码非 0 或超时则确认是否要求必填参数，并在 SKILL.md 写明用法 |
| TEST001 | info | scripts | 发现测试文件（默认不执行） | 默认不跑未知测试（可能联网或耗时） | 按提示手动运行测试，或加 --run-tests 运行 unittest discover |
| TEST002 | warn | scripts | 测试运行失败（仅显式 --run-tests） | unittest discover 返回非 0 或超时 | 手动运行同一命令查看完整输出，修复后重跑体检 |
| TRIG001 | warn | triggers | description 缺少触发场景线索（启发式） | 关键词匹配（非模型调用）：未见触发/使用/适用/use when 等触发语 | 在 description 写明典型用户说法、文件类型或任务类型 |
| TRIG002 | warn | triggers | description 缺少不触发边界（启发式） | 关键词匹配（非模型调用）：未见不触发/不用于/不适用/不负责/not for 等边界语 | 补一句“不触发于……/不用于……”排除相邻任务 |
| PORT001 | warn | portability | SKILL.md 含本机绝对用户路径 | 对他人与云端无效，且泄露本机目录结构 | 改为相对 Skill 目录路径或 <skill-dir> 占位符 |
| PORT002 | warn | portability | 脚本依赖未列明或未提供 requirements 的非标准库模块 | 云端/他人环境不保证安装第三方包 | 优先标准库；确需第三方时在 requirements.txt 列出并在 SKILL.md 写明安装步骤 |
| PORT003 | info | portability | 可选第三方依赖（try/except ImportError 包裹） | 缺失时可降级，仍建议文档注明 | 确认降级路径可用并注明可选依赖与安装命令 |
| PORT004 | warn | portability | 脚本含 Windows 反斜杠路径字面量 | 非 Windows 环境会当转义或找不到文件 | 用 pathlib.Path / os.path.join 拼接或用正斜杠 |
| PORT005 | info | portability | 平台专属调用（Windows 注册表/控制台/系统 API 或 POSIX 专属模块） | 跨平台或云端 Linux 运行可能失败 | 改跨平台实现或做可用性判断降级，并在 SKILL.md 声明平台要求 |
| PORT006 | info | portability | 文本 I/O 未指定 encoding，或中文 print 未配置 stdout 编码 | Windows 默认编码可能为 GBK，中文输出/读写可能抛编码异常 | 读写加 encoding="utf-8"；输出前 reconfigure(encoding="utf-8") 或设 PYTHONUTF8=1 |
| PORT007 | info | portability | 第三方依赖已列入 requirements.txt | 列出不等于云端自动安装 | 在 SKILL.md 写明安装命令并确认云端环境允许安装或自带 |
| CLOUD001 | error | cloud | 预计上云 ZIP 超过 20 MiB | 发布手册：ZIP ≤ 20 MiB（bohr skills preflight/upload 限制） | 删除大资产/样例数据，打包前剔除 .git、__pycache__、output、_scratch |
| CLOUD002 | warn | cloud | 单文件超过 1 MiB | 发布手册：大资源上传/加载有风险（Widget 通道上限 1 MiB） | 压缩裁剪大文件，样例改为小型示例或生成脚本 |
| CLOUD003 | warn | cloud | 目录含不应随包上传的内容（.git、__pycache__、output、_scratch、*.pyc） | 发布手册：打包前应从暂存目录剔除这些目录 | 暂存目录删除或打包时排除，只保留 SKILL.md、scripts/、references/、assets/ 等 |
| SEC001 | error | security | 疑似密钥/令牌/Cookie 泄露 | 扫描 sk- 前缀密钥、GitHub 令牌、AWS AccessKey、Slack 令牌、Bearer、Cookie 头、PEM 私钥块、长随机密钥赋值；只报位置不打印内容 | 立即移除并轮换凭据，改用环境变量或占位符；确认夹具不含真实凭据 |
| SEC002 | warn | security | 疑似邮箱地址（LICENSE 除外） | 隐私扫描：邮箱格式 | 确认是否愿意随包公开；真实邮箱删除或改占位符，测试夹具用明显假地址 |
| SEC003 | warn | security | 疑似手机号（11 位中国大陆手机号格式） | 隐私扫描：手机号格式 | 真实号码删除或脱敏，测试数据用假号 |
| SEC004 | warn | security | 其他文本含绝对用户路径（references/README/tests 等） | 泄露本机目录且不可移植 | 改为相对路径或占位符 |

## 各维度的判定口径补充

### 1. frontmatter
- 用首行与独立一行 `---` 切分 frontmatter；优先 `yaml.safe_load`；PyYAML 缺失时用内置最小解析器（仅顶层键、单行引号标量，遇到嵌套/列表可能报 FM003）。
- `name` / `description` 缺失分别记 FM004 / FM005；存在但非字符串或为空记 FM006。
- 规范外字段按 skill-creator 口径：只有 `model`、`tools`、`when_to_use`、`argument-hint`、`arguments` 算可选字段，其余记 FM007（warn，不阻断）。
- description 多行（值含换行，或原文以 `|`/`>` 开头/空值）记 FM008；长度上限 1024（error），少于 30 字符记 FM009（warn）。

### 2. 命名
- kebab-case 正则：`^[a-z0-9]+(?:-[a-z0-9]+)*$`；大写、下划线、空格、连续连字符、首尾连字符都会触发 NAME001。
- 目录名取传入路径的最终目录名（解析符号链接后），与 frontmatter `name` 精确比较（区分大小写）。
- `bohrium-` 前缀：官方公开 Skill 占用该前缀（发布手册），自建 Skill 上云前应改名，故为 warn 而非 error。

### 3. 相对路径与绝对路径
- 只扫描 `SKILL.md` 中以 `scripts/`、`references/`、`assets/` 开头的引用；含尖括号、星号、花括号、美元符、`...` 或以 `/` 结尾的占位/目录写法跳过。
- 绝对路径两种模式：Windows 盘符路径（盘符后跟分隔符，且为已知用户目录段或至少两级路径段，以避开 URL 与源码转义序列如 `\n` 的误报）；Unix 用户主目录或 `/home` 下的绝对路径。
- 扫描分工：`SKILL.md` → PORT001；`scripts/` 下脚本 → PATH002；其余文本（references/README/tests 等）→ SEC004；`LICENSE` 跳过。每文件最多报前 5 行命中。

### 4. 脚本
- 语法：读源码后在内存 `compile(src, filename, "exec")`，不写 `__pycache__`（等价于 py_compile 的语法判定）。
- 导入扫描用 AST：顶层 import 记为必需依赖；位于 `try/except (ImportError|ModuleNotFoundError|Exception|BaseException)` 内的记为可选依赖。标准库用 `sys.stdlib_module_names`，同目录 `.py` 模块及包目录视为本地模块。
- `--help`：只对同时含 `argparse` 导入与 `__main__` 守卫的 Python 脚本运行，子进程命令为 `python -B <script> --help`，工作目录为 Skill 目录，超时 15 秒，环境注入 `PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`。非 0 或超时记 PY002；缺少任一条件记 PY003 并跳过。
- 无参数直跑默认关闭，只有显式 `--run-noargs` 才执行，结果以 PY004 info 记录（非 0/超时也仅记录，不自动判错）。
- 测试：发现 `tests/` 下 `test_*.py` 或 `*_test.py` 时记 TEST001 并给出 `python -m unittest discover -s tests -v` 或 pytest 提示；只有显式 `--run-tests` 才实际运行 unittest discover（超时 120 秒），非 0/超时记 TEST002。
- 编码：open/Path.open 文本模式未指定 `encoding`、`read_text`/`write_text` 未指定 `encoding`、或源码含中文 print 且全文未出现 `reconfigure` 时记 PORT006（每类每文件首次命中）。
- 平台：导入 winreg/msvcrt/winsound/fcntl/pwd/grp/termios/tty/resource，或源码出现 ctypes.windll / os.startfile 调用记 PORT005。
- 反斜杠路径：仅当字符串字面量形如路径（多段反斜杠分隔且含常见目录名或带扩展名段）时记 PORT004，避免把正则转义当路径。

### 5. 触发 / 非触发（启发式）
- 触发线索关键词：当用户、当…时、用于、使用、适用、触发、use when、when the user、used when、use for、helps、asks…to（不区分大小写）。
- 边界线索关键词：不触发、不用于、不适用、不负责、不处理、不涉及、不属于、不做、非触发、not for、do not use、don't use、not when、avoid using。
- 报告里的自测提示词由 description 机械生成：第一句 + 引号短语生成“应触发”；边界关键词后的并列短语生成“不应触发”；三条通用边界场景（缺关键输入 / 越界要求 / 仅提关键词闲聊）。这是模板，不是模型调用结论。

### 6. 玻尔云端发布兼容
- 上云包排除：`.git`、`__pycache__`、`_scratch`、`output`、`.pytest_cache`、`.mypy_cache` 目录，以及 `.wsbaseline.json`、`.wsproject`、`.DS_Store`、`*.pyc`、`*.pyo`、符号链接。
- ZIP 体积：在内存以 `ZIP_DEFLATED` 实压得到估算字节数；`> 20 MiB` 记 CLOUD001 error；原文件总体积 >100 MiB 时跳过压缩估算退化为原始体积判断。
- 单文件 `> 1 MiB`（1,048,576 字节）记 CLOUD002 warn。
- 根目录存在 `.git`、`_scratch`、`output`，任意层存在 `__pycache__` 或 `.pyc/.pyo` 记 CLOUD003 warn（提示打包前从暂存目录剔除）。

### 7. 凭据 / 隐私（仅报位置，不打印内容）
- SEC001 模式：`sk-` 前缀长密钥、`ghp_/gho_/ghu_/ghs_/ghr_` 令牌、`github_pat_`、`AKIA` AccessKey、`xox*` Slack 令牌、`Bearer` 长令牌、`Cookie:` 长值、PEM 私钥块、常见密钥字段名后跟 ≥16 位引号字符串。
- SEC002 邮箱：忽略 `LICENSE*`、忽略 git SSH 地址、noreply 开头地址与明显占位域名（example.com / example.org / example.net）。
- SEC003 手机号：11 位、1 开头第二位 3-9，数字边界处不匹配；所在行含 doi/http/isbn 时跳过以降低误报。
- 不扫描：`output/`、`_scratch/`、`.git/`、`__pycache__/`、`.venv/`、`node_modules/`、二进制文件、大于 2 MiB 的文本文件。

## JSON 输出结构（`--json` 或 `--out-dir/*.lint.json`）

```json
{
  "tool": "scix-skill-lint",
  "version": "1.0.0",
  "generated_at": "UTC 时间",
  "fail_on": "error",
  "summary": {"skills": 1, "errors": 0, "warns": 1, "infos": 2, "verdict": "pass"},
  "skills": [
    {
      "name": "frontmatter name 或目录名",
      "dir_name": "目录名",
      "path": "绝对路径",
      "yaml_parser": "pyyaml | builtin | null",
      "excluded_from_package": ["..."],
      "counts": {"error": 0, "warn": 1, "info": 2},
      "package": {"file_count": 3, "raw_bytes": 0, "zip_bytes": 0, "largest": {"file": "SKILL.md", "bytes": 0}},
      "scripts": [{"file": "scripts/x.py", "compile": "ok", "help": "ok"}],
      "test_prompts": {"should_trigger": [], "should_not_trigger": [], "boundary": []},
      "findings": [
        {"rule_id": "NAME003", "severity": "warn", "file": "SKILL.md", "line": 2,
         "location": "SKILL.md:2", "message": "...", "suggestion": "..."}
      ]
    }
  ]
}
```
