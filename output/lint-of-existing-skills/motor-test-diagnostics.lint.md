## `motor-test-diagnostics`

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
