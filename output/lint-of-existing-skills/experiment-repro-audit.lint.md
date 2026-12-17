## `experiment-repro-audit`

- 路径：`D:\Claude\人工智能产品测试\projects\01-agent-tooling\experiment-repro-audit`
- frontmatter name：`experiment-repro-audit`（YAML 解析器：pyyaml）
- 判定：**PASS**（阈值：error）
- 计数：error 0 / warn 2 / info 1
- 上云包估算：19 个文件，原始 120.6 KiB，ZIP 估算 50.0 KiB；最大文件 `scripts/leakage_scan.py`（36.0 KiB）

### 发现（3）

| 严重度 | 规则 | 位置 | 问题 | 修复建议 |
|---|---|---|---|---|
| warn | CLOUD003 | `.git:1` | 目录含不应随包上传的内容：.git（版本库目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | CLOUD003 | `_scratch:1` | 目录含不应随包上传的内容：_scratch（一次性草稿目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| info | TEST001 | `tests:1` | 发现 1 个测试文件；本工具默认不执行 | 在 Skill 目录手动自测：python -m unittest discover -s tests -v（Windows 可用 py -3 代替 python）；或体检时加 --run-tests。 |

### 触发自测提示词（启发式生成，非模型调用）

**应触发**

- 请用 experiment-repro-audit 处理：审查机器学习/时序预测实验（如锂电池剩余寿命预测 RUL）的复现严谨性与数据泄漏风险：静态扫描实验代码中的先归一化再划分、用测试集挑 epoch/模型、滑动窗口…
- 按 experiment-repro-audit 的工作流完成一次完整任务，并说明依据或输出文件。

**不应触发**

- 下面请求不应触发 experiment-repro-audit：普通代码审查或代码质量检查。
- 下面请求不应触发 experiment-repro-audit：纯统计咨询（公式推导。
- 下面请求不应触发 experiment-repro-audit：检验方法选择）。
- 下面请求不应触发 experiment-repro-audit：单纯跑实验或调参。

**边界**

- 请求看似与 experiment-repro-audit 相关，但缺少关键输入（文件/参数/数据）：应先用一句话澄清缺什么，不硬下结论。
- 请求与 experiment-repro-audit 主题相邻但越出 description 声明的范围（例如要求跳过校验、改原稿或编造数值）：应说明不适用并停止。
- 对话只是提到与 experiment-repro-audit 相关的关键词，实际意图是闲聊或泛问：不应加载完整工作流。

### 脚本检查

| 文件 | 编译 | --help |
|---|---|---|
| `scripts/leakage_scan.py` | ok | ok |
| `scripts/summarize_results.py` | ok | ok |
