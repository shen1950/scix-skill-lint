#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scix-skill-lint 生成器离线单元测试。"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS_DIR))

import skill_report as sr  # noqa: E402

REPORT_SCRIPT = SCRIPTS_DIR / "skill_report.py"

SAMPLE_DESC = "当用户需要检查示例文件格式时使用：读取文件并输出报告。不用于修改原文件。"


def make_skill(root: Path, dir_name: str = "demo-skill") -> Path:
    skill = root / dir_name
    (skill / "scripts").mkdir(parents=True)
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\n"
        f"name: {dir_name}\n"
        f'description: "{SAMPLE_DESC}"\n'
        "---\n\n"
        "# 示例检查 Skill\n\n"
        "## 工作流\n\n"
        "1. 读取文件。\n"
        "2. 运行 `scripts/check.py`。\n\n"
        "```bash\n"
        "python scripts/check.py <file>\n"
        "```\n",
        encoding="utf-8",
    )
    (skill / "scripts" / "check.py").write_text(
        '"""检查示例文件格式并输出报告。"""\nimport argparse\n',
        encoding="utf-8",
    )
    (skill / "references" / "method.md").write_text("# 方法说明\n\n这里是方法说明。\n", encoding="utf-8")
    return skill


class SkillReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.skill = make_skill(self.tmp)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_readme_default_output(self) -> None:
        rc = sr.main(["readme", "--skill", str(self.skill), "--author", "测试作者"])
        self.assertEqual(rc, 0)
        out = self.skill / "output" / "README.draft.md"
        self.assertTrue(out.is_file())
        text = out.read_text(encoding="utf-8")
        self.assertIn("# 示例检查 Skill", text)
        self.assertIn("## 用途", text)
        self.assertIn("## 安装与使用", text)
        self.assertIn("## 目录内容", text)
        self.assertIn("scripts/check.py", text)
        self.assertIn("检查示例文件格式并输出报告", text)
        self.assertIn("测试作者", text)
        self.assertIn("不用于：修改原文件", text)

    def test_readme_does_not_overwrite_existing(self) -> None:
        out_dir = self.skill / "output"
        out_dir.mkdir()
        existing = out_dir / "README.draft.md"
        existing.write_text("ORIGINAL-CONTENT", encoding="utf-8")
        rc = sr.main(["readme", "--skill", str(self.skill)])
        self.assertEqual(rc, 0)
        self.assertEqual(existing.read_text(encoding="utf-8"), "ORIGINAL-CONTENT")
        alt = out_dir / "README.draft.1.md"
        self.assertTrue(alt.is_file())
        self.assertIn("## 用途", alt.read_text(encoding="utf-8"))
        rc2 = sr.main(["readme", "--skill", str(self.skill)])
        self.assertEqual(rc2, 0)
        self.assertTrue((out_dir / "README.draft.2.md").is_file())
        self.assertEqual(existing.read_text(encoding="utf-8"), "ORIGINAL-CONTENT")

    def test_readme_out_existing_file_preserved(self) -> None:
        keep = self.skill / "README.md"
        keep.write_text("KEEP-ME", encoding="utf-8")
        rc = sr.main(["readme", "--skill", str(self.skill), "--out", str(keep)])
        self.assertEqual(rc, 0)
        self.assertEqual(keep.read_text(encoding="utf-8"), "KEEP-ME")
        alt = self.skill / "README.1.md"
        self.assertTrue(alt.is_file())
        self.assertIn("## 目录内容", alt.read_text(encoding="utf-8"))

    def test_submission_template(self) -> None:
        rc = sr.main([
            "submit", "--skill", str(self.skill),
            "--author", "张三", "--bohrium-link", "https://agent.bohrium.com/skills/demo-skill",
        ])
        self.assertEqual(rc, 0)
        out = self.skill / "output" / "submission-draft.md"
        self.assertTrue(out.is_file())
        text = out.read_text(encoding="utf-8")
        for heading in ("## 作品用途", "## 安装与使用", "## 形态与文件", "## 能力边界", "## 作者", "## 发布链接"):
            self.assertIn(heading, text)
        self.assertIn("demo-skill", text)
        self.assertIn("张三", text)
        self.assertIn("https://agent.bohrium.com/skills/demo-skill", text)
        self.assertIn("是否含脚本：是", text)
        self.assertIn("修改原文件", text)
        self.assertIn("<待公开后粘贴仓库链接>", text)

    def test_submission_placeholders_without_author(self) -> None:
        rc = sr.main(["submit", "--skill", str(self.skill)])
        self.assertEqual(rc, 0)
        text = (self.skill / "output" / "submission-draft.md").read_text(encoding="utf-8")
        self.assertIn("<作者名", text)
        self.assertIn("<待发布后粘贴玻尔 Skill 页面链接>", text)

    def test_cli_subprocess(self) -> None:
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            [sys.executable, "-B", str(REPORT_SCRIPT), "readme", "--skill", str(self.skill)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("已写入", proc.stdout)
        self.assertTrue((self.skill / "output" / "README.draft.md").is_file())

    def test_missing_skill_dir_returns_2(self) -> None:
        rc = sr.main(["readme", "--skill", str(self.tmp / "nope")])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
