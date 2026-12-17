## `bohrium-photon-guard`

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
