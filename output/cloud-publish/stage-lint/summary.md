# 玻尔 Skill 体检报告（scix-skill-lint）

- 工具：scix-skill-lint 1.0.0
- 生成时间（UTC）：2026-12-17T19:14:32Z
- 体检对象：1 个目录
- 判定：**PASS**（退出阈值：error）
- 合计：error 0 / warn 0 / info 1

## 汇总

| Skill | 判定 | error | warn | info | 文件数 | ZIP 估算 |
|---|---|---|---|---|---|---|
| `scix-skill-lint` | PASS | 0 | 0 | 1 | 4 | 37.8 KiB |

## 1. `scix-skill-lint`

- 路径：`D:\Claude\人工智能产品测试\projects\01-agent-tooling\scix-skill-lint\_scratch\cloud-stage\scix-skill-lint`
- frontmatter name：`scix-skill-lint`（YAML 解析器：pyyaml）
- 判定：**PASS**（阈值：error）
- 计数：error 0 / warn 0 / info 1
- 上云包估算：4 个文件，原始 105.4 KiB，ZIP 估算 37.8 KiB；最大文件 `scripts/skill_lint.py`（69.1 KiB）

### 发现（1）

| 严重度 | 规则 | 位置 | 问题 | 修复建议 |
|---|---|---|---|---|
| info | PORT003 | `scripts/skill_lint.py:444` | 可选第三方依赖 `yaml`（try/except 导入，第 444 行） | 确认降级路径可用，并在 SKILL.md/README 注明可选依赖与安装命令。 |

### 触发自测提示词（启发式生成，非模型调用）

**应触发**

- 请用 scix-skill-lint 处理：玻尔·科学空间（Bohrium / SciX）本地 Skill 上云前体检与发布助手：检查 frontmatter、命名（kebab-case、bohrium-…
- 用户说「体检这个 Skill」（期望触发 scix-skill-lint）
- 用户说「上云前检查」（期望触发 scix-skill-lint）
- 用户说「发布前检查 SKILL.md」（期望触发 scix-skill-lint）
- 按 scix-skill-lint 的工作流完成一次完整任务，并说明依据或输出文件。

**不应触发**

- 下面请求不应触发 scix-skill-lint：实际执行 bohr skills 发布或登录命令。
- 下面请求不应触发 scix-skill-lint：不修改 Skill 业务逻辑或修复代码。
- 下面请求不应触发 scix-skill-lint：Skill 内容质量评审或学术审稿。
- 下面请求不应触发 scix-skill-lint：检查非 Skill 目录的普通代码仓库。

**边界**

- 请求看似与 scix-skill-lint 相关，但缺少关键输入（文件/参数/数据）：应先用一句话澄清缺什么，不硬下结论。
- 请求与 scix-skill-lint 主题相邻但越出 description 声明的范围（例如要求跳过校验、改原稿或编造数值）：应说明不适用并停止。
- 对话只是提到与 scix-skill-lint 相关的关键词，实际意图是闲聊或泛问：不应加载完整工作流。

### 脚本检查

| 文件 | 编译 | --help |
|---|---|---|
| `scripts/skill_lint.py` | ok | ok |
| `scripts/skill_report.py` | ok | ok |
