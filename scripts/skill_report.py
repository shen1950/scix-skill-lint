#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scix-skill-lint 生成器：为 Skill 生成 README.md 草稿与玻尔生态共建提交说明模板。

默认写到 <skill_dir>/output/ 下；任何输出都不会覆盖已存在的文件（冲突时自动改用
带序号的新文件名，如 README.draft.1.md），并打印实际写入路径。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

sys.dont_write_bytecode = True

from skill_lint import (  # noqa: E402
    enable_utf8_stdio,
    extract_boundary_clauses,
    iter_tree,
    parse_skill_frontmatter,
)

DEFAULT_README_NAME = "README.draft.md"
DEFAULT_SUBMIT_NAME = "submission-draft.md"


def _summarize_file(path: Path) -> str:
    if path.suffix.lower() == ".py":
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        m = re.search(r'^\s*"""(.*?)"""', text, re.DOTALL | re.MULTILINE)
        if m:
            first = m.group(1).strip().splitlines()
            if first:
                return first[0].strip()[:80]
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("#") and not s.startswith("#!"):
                return s.lstrip("# ").strip()[:80]
        return ""
    if path.suffix.lower() in (".md", ".markdown", ".txt", ".rst"):
        try:
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                s = line.strip().lstrip("#").strip()
                if s:
                    return s[:80]
        except OSError:
            return ""
    return ""


def _inventory(skill_dir: Path) -> List[Tuple[str, str]]:
    rows: List[Tuple[str, str]] = []
    md = skill_dir / "SKILL.md"
    if md.is_file():
        rows.append(("SKILL.md", "技能说明与工作流（frontmatter + 正文）"))
    for sub in ("scripts", "references", "assets", "tests"):
        d = skill_dir / sub
        if d.is_dir():
            for rel, p in iter_tree(d, skip_dirs={"__pycache__", ".git"}):
                rows.append((f"{sub}/{rel}", _summarize_file(p)))
    return rows


def _extract_headings(body: str) -> List[Tuple[int, str]]:
    out: List[Tuple[int, str]] = []
    for line in body.splitlines():
        m = re.match(r"^(#{2,3})\s+(.+?)\s*$", line)
        if m:
            out.append((len(m.group(1)), m.group(2)))
    return out


def _extract_first_code_block(body: str) -> str:
    m = re.search(r"```[A-Za-z0-9_-]*\n(.*?)```", body, re.DOTALL)
    if m:
        return m.group(1).strip()
    return ""


def generate_readme(skill_dir: Path, author: str = "") -> str:
    meta, body, errors = parse_skill_frontmatter(skill_dir)
    name = meta.get("name") or skill_dir.name
    desc = meta.get("description") or "（未从 SKILL.md frontmatter 读到 description，请补充：这个 Skill 做什么、解决什么问题。）"
    title = name
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("# "):
            title = s[2:].strip()
            break
    headings = _extract_headings(body)
    rows = _inventory(skill_dir)
    example = _extract_first_code_block(body)
    boundaries = extract_boundary_clauses(meta.get("description") or "")
    boundary_text = (
        "\n".join(f"- 不用于：{c}" for c in boundaries)
        if boundaries
        else "（description 未写明不触发边界，请补充“不触发于……”）"
    )

    lines: List[str] = []
    lines.append(f"# {title}")
    lines.append("")
    lines.append("> 本文件由 scix-skill-lint 生成的 README 草稿（不覆盖已有文件）。请作者核对事实后修订。")
    if errors:
        lines.append(f"> 生成时读取 SKILL.md 的提示：{'；'.join(errors)}")
    lines.append("")
    lines.append("## 用途")
    lines.append("")
    lines.append(desc)
    lines.append("")
    lines.append("## 安装与使用")
    lines.append("")
    lines.append("- 玻尔·科学空间（云端）：把本目录打包为 ZIP（≤20 MiB）走 `bohr skills preflight` → `commit` → `draft publish-check` → `draft publish` 发布；发布后在玻尔客户端/科学空间启用。")
    lines.append("- 本地使用：把本目录复制到本地 skills 目录（玻尔客户端常见为 `~/.bohrium/skills/`，DSH 为 `~/.dsh/skills`），刷新或重启会话后通过自然语言触发。")
    lines.append("- 下文命令中的 `<skill-dir>` 指本目录（即 `SKILL.md` 所在目录）。")
    lines.append("")
    lines.append("## 工作流概要")
    lines.append("")
    if headings:
        for level, text in headings:
            indent = "  " * (level - 2)
            lines.append(f"{indent}- {text}")
    else:
        lines.append("- （SKILL.md 正文未发现二级/三级标题，请按实际工作流补充）")
    lines.append("")
    lines.append("## 目录内容")
    lines.append("")
    lines.append("| 文件 | 说明 |")
    lines.append("|---|---|")
    for path_txt, summary in rows:
        lines.append(f"| `{path_txt}` | {summary or '（待补充说明）'} |")
    lines.append("")
    lines.append("## 使用示例")
    lines.append("")
    lines.append("```bash")
    lines.append(example or "<把用户会说的话或会运行的命令写在这里>")
    lines.append("```")
    lines.append("")
    lines.append("## 边界")
    lines.append("")
    lines.append(boundary_text)
    lines.append("")
    lines.append("## 作者与许可")
    lines.append("")
    lines.append(f"- 作者：{author or '<作者名>'}")
    lines.append("- 许可：MIT（见 LICENSE）")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def generate_submission(
    skill_dir: Path,
    author: str = "",
    bohrium_link: str = "",
    github_link: str = "",
) -> str:
    meta, body, errors = parse_skill_frontmatter(skill_dir)
    name = meta.get("name") or skill_dir.name
    desc = meta.get("description") or "（请补充：这个 Skill 做什么、解决什么问题、面向谁）"
    first_sentence = re.split(r"[。.!！?？;\n]", desc.strip(), maxsplit=1)[0].strip() if desc else ""
    boundaries = extract_boundary_clauses(meta.get("description") or "")
    inv = _inventory(skill_dir)
    script_count = sum(1 for p, _ in inv if p.startswith("scripts/"))
    files_txt = "、".join(f"`{p}`" for p, _ in inv[:12])
    if len(inv) > 12:
        files_txt += f" 等共 {len(inv)} 个文件"
    boundary_text = (
        "\n".join(f"- {c}" for c in boundaries)
        if boundaries
        else "- <请补充：不触发于……（与同领域相邻任务的边界）>"
    )

    lines: List[str] = []
    lines.append(f"# 玻尔生态共建提交说明（草稿）：{name}")
    lines.append("")
    lines.append("> 本文件由 scix-skill-lint 生成；带 `<...>` 的占位内容请在提交前补齐。")
    if errors:
        lines.append(f"> 生成时读取 SKILL.md 的提示：{'；'.join(errors)}")
    lines.append("")
    lines.append("## 作品用途")
    lines.append("")
    lines.append(desc)
    lines.append("")
    lines.append("## 安装与使用")
    lines.append("")
    lines.append(f"- 形态：玻尔 Skill（本地 Skill 包，云端名称 `{name}`，与 frontmatter name 一致）")
    lines.append("- 本地使用：复制本目录到本地 skills 目录（如 `~/.bohrium/skills/`），刷新会话后直接用自然语言触发。")
    lines.append("- 云端安装（发布后）：在玻尔客户端 / 科学空间启用；发布链路：`bohr skills preflight --file <name>.zip` → `bohr skills commit --staging-id <id> --action create` → `bohr skills draft get <id>` → `draft publish-check` → `draft publish` → `visibility <name> --visibility private`。")
    lines.append("- 示例请求：<写 1-2 条用户会说的话，例如直接引用 description 里的触发短语>")
    lines.append("")
    lines.append("## 形态与文件")
    lines.append("")
    lines.append("- 类型：Skill")
    lines.append(f"- 是否含脚本：{'是（' + str(script_count) + ' 个脚本文件）' if script_count else '否'}")
    lines.append(f"- 文件清单：{files_txt}")
    lines.append("- 打包提示：只保留 SKILL.md、scripts/、references/、assets/ 等所需内容，剔除 .git、__pycache__、output、_scratch。")
    lines.append("")
    lines.append("## 能力边界")
    lines.append("")
    lines.append(f"- 适用：{first_sentence or '<请补充：这个 Skill 适合什么任务>'}")
    lines.append("- 不适用：")
    for line in boundary_text.splitlines():
        lines.append(f"  {line}")
    lines.append("")
    lines.append("## 作者")
    lines.append("")
    lines.append(author or "<作者名 / 署名 / 主页（可选）>")
    lines.append("")
    lines.append("## 发布链接")
    lines.append("")
    lines.append(f"- 玻尔·科学空间：{bohrium_link or '<待发布后粘贴玻尔 Skill 页面链接>'}")
    lines.append(f"- GitHub（可选）：{github_link or '<待公开后粘贴仓库链接>'}")
    lines.append("")
    lines.append("## 备注")
    lines.append("")
    lines.append(f"- 体检摘要：运行 `python scripts/skill_lint.py <skill-dir>` 后填入 error/warn 数量（当前请以实际运行结果为准）。")
    lines.append("- 关键词 / 标签：<可选，便于 bohr skills search 按 description 命中>")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_new_file(path: Path, content: str) -> Path:
    """写入新文件；若目标已存在则自动改用 <stem>.1<suffix>、<stem>.2<suffix>…，绝不覆盖。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        stem, suffix = path.stem, path.suffix
        chosen: Optional[Path] = None
        for i in range(1, 1000):
            cand = path.with_name(f"{stem}.{i}{suffix}")
            if not cand.exists():
                chosen = cand
                break
        if chosen is None:
            raise RuntimeError(f"无法为 {path} 找到不冲突的文件名")
        path = chosen
    path.write_text(content, encoding="utf-8")
    return path


def _resolve_out(skill_dir: Path, out: Optional[str], default_name: str) -> Path:
    if not out:
        return skill_dir / "output" / default_name
    p = Path(out)
    if p.exists() and p.is_dir():
        return p / default_name
    if out.endswith(("/", "\\")):
        return p / default_name
    return p


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="skill_report.py",
        description="为玻尔 Skill 生成 README 草稿与生态共建提交说明模板（不覆盖已有文件）。",
    )
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("readme", help="生成 README.md 草稿")
    r.add_argument("--skill", required=True, help="Skill 目录")
    r.add_argument("--out", help="输出文件或目录（默认 <skill>/output/README.draft.md；不覆盖已有文件）")
    r.add_argument("--author", default="", help="作者署名（写入 README）")

    s = sub.add_parser("submit", help="生成玻尔生态共建提交说明模板")
    s.add_argument("--skill", required=True, help="Skill 目录")
    s.add_argument("--out", help="输出文件或目录（默认 <skill>/output/submission-draft.md；不覆盖已有文件）")
    s.add_argument("--author", default="", help="作者署名")
    s.add_argument("--bohrium-link", default="", help="玻尔·科学空间发布链接（可选）")
    s.add_argument("--github-link", default="", help="GitHub 仓库链接（可选）")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    enable_utf8_stdio()
    args = build_parser().parse_args(argv)
    skill_dir = Path(args.skill)
    if not skill_dir.is_dir():
        print(f"错误：Skill 目录不存在：{args.skill}", file=sys.stderr)
        return 2
    if not (skill_dir / "SKILL.md").is_file():
        print(f"错误：{skill_dir} 缺少 SKILL.md", file=sys.stderr)
        return 2
    skill_dir = skill_dir.resolve()
    if args.command == "readme":
        content = generate_readme(skill_dir, author=args.author)
        target = _resolve_out(skill_dir, args.out, DEFAULT_README_NAME)
    else:
        content = generate_submission(
            skill_dir,
            author=args.author,
            bohrium_link=args.bohrium_link,
            github_link=args.github_link,
        )
        target = _resolve_out(skill_dir, args.out, DEFAULT_SUBMIT_NAME)
    final_path = write_new_file(target, content)
    print(f"已写入：{final_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
