## `citation-audit`

- 路径：`D:\Claude\人工智能产品测试\projects\01-agent-tooling\citation-audit`
- frontmatter name：`citation-audit`（YAML 解析器：pyyaml）
- 判定：**PASS**（阈值：error）
- 计数：error 0 / warn 10 / info 2
- 上云包估算：18 个文件，原始 159.8 KiB，ZIP 估算 55.4 KiB；最大文件 `scripts/verify_refs.py`（75.7 KiB）

### 发现（12）

| 严重度 | 规则 | 位置 | 问题 | 修复建议 |
|---|---|---|---|---|
| warn | CLOUD003 | `.git:1` | 目录含不应随包上传的内容：.git（版本库目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | SEC004 | `README.md:44` | 文本含绝对用户路径（第 44 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | SEC004 | `STATUS.md:9` | 文本含绝对用户路径（第 9 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | SEC004 | `STATUS.md:36` | 文本含绝对用户路径（第 36 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | SEC004 | `STATUS.md:54` | 文本含绝对用户路径（第 54 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | CLOUD003 | `_scratch:1` | 目录含不应随包上传的内容：_scratch（一次性草稿目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | CLOUD003 | `output:1` | 目录含不应随包上传的内容：output（本地产出/报告目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | CLOUD003 | `scripts/__pycache__:1` | 目录含不应随包上传的内容：__pycache__（Python 字节码缓存） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| info | PORT003 | `scripts/verify_refs.py:947` | 可选第三方依赖 `docx`（try/except 导入，第 947 行） | 确认降级路径可用，并在 SKILL.md/README 注明可选依赖与安装命令。 |
| info | TEST001 | `tests:1` | 发现 2 个测试文件；本工具默认不执行 | 在 Skill 目录手动自测：python -m unittest discover -s tests -v（Windows 可用 py -3 代替 python）；或体检时加 --run-tests。 |
| warn | CLOUD003 | `tests/__pycache__:1` | 目录含不应随包上传的内容：__pycache__（Python 字节码缓存） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | CLOUD003 | `tests/fixtures/__pycache__:1` | 目录含不应随包上传的内容：__pycache__（Python 字节码缓存） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |

### 触发自测提示词（启发式生成，非模型调用）

**应触发**

- 请用 citation-audit 处理：核对参考文献、查引用真伪、校验 DOI、投稿或审稿前检查引文时使用：解析
- 按 citation-audit 的工作流完成一次完整任务，并说明依据或输出文件。

**不应触发**

- 下面请求不应触发 citation-audit：文献综述或论文写作。
- 下面请求不应触发 citation-audit：查新检索。
- 下面请求不应触发 citation-audit：文献推荐。
- 下面请求不应触发 citation-audit：单纯调整参考文献格式或排版。

**边界**

- 请求看似与 citation-audit 相关，但缺少关键输入（文件/参数/数据）：应先用一句话澄清缺什么，不硬下结论。
- 请求与 citation-audit 主题相邻但越出 description 声明的范围（例如要求跳过校验、改原稿或编造数值）：应说明不适用并停止。
- 对话只是提到与 citation-audit 相关的关键词，实际意图是闲聊或泛问：不应加载完整工作流。

### 脚本检查

| 文件 | 编译 | --help |
|---|---|---|
| `scripts/verify_refs.py` | ok | ok |
