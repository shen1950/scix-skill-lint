# 玻尔 Skill 体检报告（scix-skill-lint）

- 工具：scix-skill-lint 1.0.0
- 生成时间（UTC）：2026-12-17T17:58:19Z
- 体检对象：4 个目录
- 判定：**PASS**（退出阈值：error）
- 合计：error 0 / warn 28 / info 8

## 汇总

| Skill | 判定 | error | warn | info | 文件数 | ZIP 估算 |
|---|---|---|---|---|---|---|
| `bohrium-photon-guard` | PASS | 0 | 6 | 2 | 15 | 25.1 KiB |
| `motor-test-diagnostics` | PASS | 0 | 10 | 3 | 19 | 319.5 KiB |
| `citation-audit` | PASS | 0 | 10 | 2 | 18 | 55.4 KiB |
| `experiment-repro-audit` | PASS | 0 | 2 | 1 | 19 | 50.0 KiB |

## 1. `bohrium-photon-guard`

- 路径：`D:\Claude\人工智能产品测试\projects\01-agent-tooling\bohrium-photon-guard`
- frontmatter name：`bohrium-photon-guard`（YAML 解析器：pyyaml）
- 判定：**PASS**（阈值：error）
- 计数：error 0 / warn 6 / info 2
- 上云包估算：15 个文件，原始 54.3 KiB，ZIP 估算 25.1 KiB；最大文件 `tests/test_photon_guard.py`（13.2 KiB）

### 发现（8）

| 严重度 | 规则 | 位置 | 问题 | 修复建议 |
|---|---|---|---|---|
| warn | CLOUD003 | `.git:1` | 目录含不应随包上传的内容：.git（版本库目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | SEC004 | `README.md:24` | 文本含绝对用户路径（第 24 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | NAME003 | `SKILL.md:2` | name `bohrium-photon-guard` 使用官方 bohrium- 前缀，上云前应改名 | 上云前改名为 scix-* 或自有前缀（同时改目录名与正文称呼）；在暂存目录改，不要破坏本机原件。 |
| warn | SEC004 | `STATUS.md:17` | 文本含绝对用户路径（第 17 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | CLOUD003 | `_scratch:1` | 目录含不应随包上传的内容：_scratch（一次性草稿目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | CLOUD003 | `output:1` | 目录含不应随包上传的内容：output（本地产出/报告目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| info | PY003 | `scripts/_bohrium_common.py:1` | Python 脚本未发现 argparse，跳过 --help 运行检查 | 若脚本供 Agent 直接调用，建议增加 argparse 与 `if __name__ == "__main__":` 入口；库模块可忽略。 |
| info | TEST001 | `tests:1` | 发现 1 个测试文件；本工具默认不执行 | 在 Skill 目录手动自测：python -m unittest discover -s tests -v（Windows 可用 py -3 代替 python）；或体检时加 --run-tests。 |

### 触发自测提示词（启发式生成，非模型调用）

**应触发**

- 请用 bohrium-photon-guard 处理：查询玻尔·科学空间（Bohrium / SciX）的光子余额、本月套餐剩余、额外光子、会员与礼包到期日以及光子收支流水对账
- 用户说「玻尔光子还剩多少」（期望触发 bohrium-photon-guard）
- 用户说「套餐什么时候到期」（期望触发 bohrium-photon-guard）
- 用户说「开审稿前看看额度」（期望触发 bohrium-photon-guard）
- 按 bohrium-photon-guard 的工作流完成一次完整任务，并说明依据或输出文件。

**不应触发**

- 下面请求不应触发 bohrium-photon-guard：充值。
- 下面请求不应触发 bohrium-photon-guard：支付。
- 下面请求不应触发 bohrium-photon-guard：修改账号或重新登录。
- 下面请求不应触发 bohrium-photon-guard：Qoder。

**边界**

- 请求看似与 bohrium-photon-guard 相关，但缺少关键输入（文件/参数/数据）：应先用一句话澄清缺什么，不硬下结论。
- 请求与 bohrium-photon-guard 主题相邻但越出 description 声明的范围（例如要求跳过校验、改原稿或编造数值）：应说明不适用并停止。
- 对话只是提到与 bohrium-photon-guard 相关的关键词，实际意图是闲聊或泛问：不应加载完整工作流。

### 脚本检查

| 文件 | 编译 | --help |
|---|---|---|
| `scripts/_bohrium_common.py` | ok | skipped |
| `scripts/photon_audit.py` | ok | ok |
| `scripts/photon_status.py` | ok | ok |

## 2. `motor-test-diagnostics`

- 路径：`D:\Claude\人工智能产品测试\projects\01-agent-tooling\motor-test-diagnostics`
- frontmatter name：`motor-test-diagnostics`（YAML 解析器：pyyaml）
- 判定：**PASS**（阈值：error）
- 计数：error 0 / warn 10 / info 3
- 上云包估算：19 个文件，原始 932.3 KiB，ZIP 估算 319.5 KiB；最大文件 `tests/fixtures/vibration_bpfo.csv`（351.5 KiB）

### 发现（13）

| 严重度 | 规则 | 位置 | 问题 | 修复建议 |
|---|---|---|---|---|
| warn | CLOUD003 | `.git:1` | 目录含不应随包上传的内容：.git（版本库目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | SEC004 | `STATUS.md:17` | 文本含绝对用户路径（第 17 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | SEC004 | `STATUS.md:44` | 文本含绝对用户路径（第 44 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | SEC002 | `STATUS.md:67` | 疑似邮箱地址（第 67 行，内容已隐藏） | 确认是否愿意随包公开；真实邮箱请删除或改为占位符/公开联系页，测试夹具用明显假地址。 |
| warn | SEC002 | `STATUS.md:74` | 疑似邮箱地址（第 74 行，内容已隐藏） | 确认是否愿意随包公开；真实邮箱请删除或改为占位符/公开联系页，测试夹具用明显假地址。 |
| warn | SEC004 | `STATUS.md:74` | 文本含绝对用户路径（第 74 行），不可移植且可能泄露本机目录 | 改为相对路径或占位符。 |
| warn | CLOUD003 | `_scratch:1` | 目录含不应随包上传的内容：_scratch（一次性草稿目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | CLOUD003 | `output:1` | 目录含不应随包上传的内容：output（本地产出/报告目录） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| warn | CLOUD003 | `scripts/__pycache__:1` | 目录含不应随包上传的内容：__pycache__（Python 字节码缓存） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |
| info | PY003 | `scripts/dsp_core.py:1` | Python 脚本未发现 argparse，跳过 --help 运行检查 | 若脚本供 Agent 直接调用，建议增加 argparse 与 `if __name__ == "__main__":` 入口；库模块可忽略。 |
| info | PORT003 | `scripts/dsp_core.py:9` | 可选第三方依赖 `numpy`（try/except 导入，第 9 行） | 确认降级路径可用，并在 SKILL.md/README 注明可选依赖与安装命令。 |
| info | TEST001 | `tests:1` | 发现 1 个测试文件；本工具默认不执行 | 在 Skill 目录手动自测：python -m unittest discover -s tests -v（Windows 可用 py -3 代替 python）；或体检时加 --run-tests。 |
| warn | CLOUD003 | `tests/__pycache__:1` | 目录含不应随包上传的内容：__pycache__（Python 字节码缓存） | 复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。 |

### 触发自测提示词（启发式生成，非模型调用）

**应触发**

- 请用 motor-test-diagnostics 处理：电机测试与故障诊断辅助 Skill：计算感应电机/PMSM 故障特征频率（断条边频、气隙偏心、BPFO/BPFI/BSF/FTF、槽通过、齿轮啮合、齿槽转矩），…
- 用户说「分析这段电机电流数据」（期望触发 motor-test-diagnostics）
- 用户说「算一下轴承故障特征频率」（期望触发 motor-test-diagnostics）
- 用户说「转矩波动频谱分解」（期望触发 motor-test-diagnostics）
- 按 motor-test-diagnostics 的工作流完成一次完整任务，并说明依据或输出文件。

**不应触发**

- 下面请求不应触发 motor-test-diagnostics：通用电路设计。
- 下面请求不应触发 motor-test-diagnostics：控制器/驱动器硬件设计。
- 下面请求不应触发 motor-test-diagnostics：纯信号处理算法教学。
- 下面请求不应触发 motor-test-diagnostics：与电机测试无关的泛化振动/音频分析。

**边界**

- 请求看似与 motor-test-diagnostics 相关，但缺少关键输入（文件/参数/数据）：应先用一句话澄清缺什么，不硬下结论。
- 请求与 motor-test-diagnostics 主题相邻但越出 description 声明的范围（例如要求跳过校验、改原稿或编造数值）：应说明不适用并停止。
- 对话只是提到与 motor-test-diagnostics 相关的关键词，实际意图是闲聊或泛问：不应加载完整工作流。

### 脚本检查

| 文件 | 编译 | --help |
|---|---|---|
| `scripts/dsp_core.py` | ok | skipped |
| `scripts/fault_frequencies.py` | ok | ok |
| `scripts/report_render.py` | ok | ok |
| `scripts/spectrum_analyze.py` | ok | ok |

## 3. `citation-audit`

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

## 4. `experiment-repro-audit`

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
