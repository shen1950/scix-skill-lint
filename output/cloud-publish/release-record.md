# 玻尔云端发布记录 — scix-skill-lint（2026-12-18）

## 结果摘要

| 项 | 值 |
|---|---|
| 云端名称 | `scix-skill-lint` |
| skillId（stableSkillId） | `2590` |
| versionId（currentPublishedVersionId） | `skillver_Im4brpSnnGcu6Bv8NlQ0Mase` |
| 版本 | v1.0.0（versionNumber 1，legacyVersionLabel `1.0.0`） |
| 发布时间（UTC） | 2026-12-17T19:14:48.389Z |
| checksum（sha256-v1） | `eeb997d364fc06d3a5c6c56f006d75bc80593e5ae67c11f723d3cf43e1fb2164` |
| 附件文件数 / 字节 | 3 / 107978（SKILL.md 作为 skillContent 单独校验通过） |
| publish-check | `publishable=true`，draft_revision / skill_md / manifest / file_integrity / package 全部 passed，issues 为空 |
| visibility | 先 `private`（ok）→ 再尝试 `public`（ok，返回 `visibility: public`） |
| detail 回读 | `stableSkillId=2590`、`currentPublishedVersionId=skillver_Im4brpSnnGcu6Bv8NlQ0Mase`、`versioningState=ready`、`scixVisible=False`、`certified=False` |
| 版本列表回读 | 1 条：skillId 2590 / v1 / 同 versionId |

> `scixVisible=false`：可见性 public 已设置成功，但 ScienceX 科学空间展示开关仍需平台审核/人工开启（`certified=false`），本轮未处理，列入待办。

## 执行链路（全部退出码 0）

1. 查重：`bohr skills list` 无 `scix-skill-lint`；`bohr skills search --query scix-skill-lint` total=0。
2. 暂存包：`_scratch/cloud-stage/scix-skill-lint/`，仅 `SKILL.md`、`scripts/skill_lint.py`、`scripts/skill_report.py`、`references/rules.md`；ZIP 为单层目录 `scix-skill-lint/`，39,185 字节。
3. 暂存包体检：`output/cloud-publish/stage-lint/`，**error 0 / warn 0 / info 1**（仅可选 PyYAML 依赖提示）。
4. `bohr skills preflight --file _scratch/cloud-stage/scix-skill-lint.zip` → stagingId `ebf5eafc-9e0f-4505-a166-efed819181ac`，`conflict: null`。
5. `bohr skills commit --staging-id <id> --action create --yes` → `id=2590, name=scix-skill-lint, status=drafted, draftRevision=1`。
6. `bohr skills draft get 2590` → revision 1，manifest.name=scix-skill-lint，files：references/rules.md、scripts/skill_lint.py、scripts/skill_report.py。
7. `bohr skills draft publish-check 2590 --expected-revision 1` → publishable=true，五项检查全 passed。
8. `bohr skills draft publish 2590 --expected-revision 1 --yes` → version.id `skillver_Im4brpSnnGcu6Bv8NlQ0Mase`，legacyVersionLabel `1.0.0`。
9. `bohr skills visibility scix-skill-lint --visibility private --yes` → ok。
10. `bohr skills visibility scix-skill-lint --visibility public --yes` → ok（公开可见性已生效）。
11. 回读：`bohr skills detail scix-skill-lint`、`bohr skills list`、`bohr skills search`、`bohr skills versions list 2590`。

## 回执文件（output/cloud-publish/receipts/）

| 文件 | 内容 |
|---|---|
| `01-preflight.json` | preflight 回执（stagingId、conflict=null、expiresAt） |
| `02-commit.json` | commit 回执（skillId 2590、draftRevision 1） |
| `03-draft-get.json` | 草稿内容与文件清单 |
| `04-publish-check.json` | publish-check 回执（publishable=true、checksum、五项 checks） |
| `05-publish.json` | 发布回执（versionId、v1.0.0、publishedAt、manifest） |
| `06-visibility-private.json` | 设置 private 回执 |
| `07-visibility-public.json` | 设置 public 回执 |
| `08-detail.json` | 发布后 detail 回读（scixVisible=false、versioningState=ready 等） |
| `09-list.json` | skills list 回读（含 scix-skill-lint 1 条） |
| `10-versions.json` | versions list 回读（v1） |

（各命令 stderr 单独保存在同名 `.stderr.txt`，均为空或仅无害提示；未记录任何凭据/AccessKey。）

## 待办

- `scixVisible=false`：科学空间展示开关未开（`certified=false`），需按平台流程审核或在玻尔网页端手动开启。
- 云端公开审核状态/页面链接未在 CLI 回执中直接给出；如需要可稍后在玻尔网页个人中心核对并补充链接。
- 后续如需更新版本：重新打包 → preflight → commit（action=replace 按回执）→ publish-check → publish。
