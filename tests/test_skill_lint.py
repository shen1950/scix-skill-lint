#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scix-skill-lint 离线单元测试（标准库 unittest，合成夹具）。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional
from unittest import mock

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS_DIR))

import skill_lint as sl  # noqa: E402

LINT_SCRIPT = SCRIPTS_DIR / "skill_lint.py"

GOOD_DESC = (
    "当用户需要检查示例文件格式是否规范时使用：解析文件并输出检查报告。"
    "不用于修改原文件，也不用于与格式检查无关的普通问答。"
)

GOOD_BODY = """# 示例检查 Skill

当用户提出格式检查请求时使用本 Skill。

## 工作流

1. 读取输入文件。
2. 运行 scripts/check.py 输出结果。
3. 汇报发现。

## 限制

只做检查，不修改文件。
"""

GOOD_SCRIPT = '''#!/usr/bin/env python3
"""示例检查脚本。"""
import argparse
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="示例检查脚本")
    parser.add_argument("path", nargs="?", help="待检查文件")
    parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _env() -> Dict[str, str]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def write_raw_skill(root: Path, dir_name: str, skill_md: str, files: Optional[Dict[str, str]] = None) -> Path:
    skill_dir = root / dir_name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    for rel, content in (files or {}).items():
        p = skill_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return skill_dir


def make_skill(
    root: Path,
    dir_name: str = "demo-skill",
    name: Optional[str] = None,
    description: str = GOOD_DESC,
    body: str = GOOD_BODY,
    extra_fm: str = "",
    files: Optional[Dict[str, str]] = None,
    include_good_script: bool = True,
) -> Path:
    nm = name if name is not None else dir_name
    skill_md = (
        "---\n"
        f"name: {nm}\n"
        f'description: "{description}"\n'
        f"{extra_fm}"
        "---\n\n"
        f"{body}"
    )
    all_files: Dict[str, str] = {}
    if include_good_script:
        all_files["scripts/check.py"] = GOOD_SCRIPT
    all_files.update(files or {})
    return write_raw_skill(root, dir_name, skill_md, all_files)


def lint_ids(skill_dir: Path, **option_kwargs) -> Dict[str, str]:
    report = sl.lint_skill(skill_dir, sl.LintOptions(**option_kwargs))
    return {f["rule_id"]: f["severity"] for f in report["findings"]}


def run_cli(*args: str, timeout: int = 90) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(LINT_SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_env(),
        timeout=timeout,
    )


class SkillLintBasics(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_good_skill_has_zero_findings(self) -> None:
        skill = make_skill(self.tmp)
        report = sl.lint_skill(skill, sl.LintOptions())
        self.assertEqual(report["findings"], [], report["findings"])
        self.assertEqual(report["counts"], {"error": 0, "warn": 0, "info": 0})
        self.assertEqual(report["name"], "demo-skill")
        self.assertEqual(report["scripts"][0]["compile"], "ok")
        self.assertEqual(report["scripts"][0]["help"], "ok")

    def test_missing_skill_md(self) -> None:
        skill = self.tmp / "no-md"
        skill.mkdir()
        ids = lint_ids(skill)
        self.assertEqual(ids.get("FM001"), "error")

    def test_missing_frontmatter(self) -> None:
        skill = write_raw_skill(self.tmp, "raw-md", "# 没有 frontmatter 的标题\n\n正文几行。\n")
        ids = lint_ids(skill)
        self.assertEqual(ids.get("FM002"), "error")

    def test_yaml_parse_error(self) -> None:
        skill = write_raw_skill(
            self.tmp, "bad-yaml",
            '---\nname: bad-yaml\ndescription: "未闭合引号\n---\n\n# 标题\n\n正文内容足够多。\n第二行。\n第三行。\n第四行。\n',
        )
        ids = lint_ids(skill)
        self.assertEqual(ids.get("FM003"), "error")

    def test_missing_description(self) -> None:
        skill = write_raw_skill(
            self.tmp, "no-desc",
            "---\nname: no-desc\n---\n\n# 标题\n\n一行\n二行\n三行\n四行\n五行\n",
        )
        ids = lint_ids(skill)
        self.assertEqual(ids.get("FM005"), "error")

    def test_extra_fields_warn_only(self) -> None:
        skill = make_skill(self.tmp, extra_fm="version: 1.2.3\nauthor: someone\n")
        report = sl.lint_skill(skill, sl.LintOptions())
        ids = {f["rule_id"]: f["severity"] for f in report["findings"]}
        self.assertEqual(ids.get("FM007"), "warn")
        self.assertEqual(report["counts"]["error"], 0)
        self.assertFalse(sl._skill_fails(report["findings"], "error"))
        self.assertTrue(sl._skill_fails(report["findings"], "warn"))

    def test_non_kebab_name(self) -> None:
        skill = make_skill(self.tmp, dir_name="My_Skill", name="My_Skill")
        ids = lint_ids(skill)
        self.assertEqual(ids.get("NAME001"), "error")
        self.assertNotIn("NAME002", ids)

    def test_bohrium_prefix_warn(self) -> None:
        skill = make_skill(self.tmp, dir_name="bohrium-demo", name="bohrium-demo")
        ids = lint_ids(skill)
        self.assertEqual(ids.get("NAME003"), "warn")
        self.assertNotIn("NAME001", ids)
        self.assertNotIn("NAME002", ids)

    def test_dir_name_mismatch(self) -> None:
        skill = make_skill(self.tmp, dir_name="actual-dir", name="other-name")
        ids = lint_ids(skill)
        self.assertEqual(ids.get("NAME002"), "error")

    def test_description_too_long(self) -> None:
        long_desc = "当用户需要检查格式时使用：" + ("很长的描述" * 260) + "。不用于其他任务。"
        skill = make_skill(self.tmp, description=long_desc)
        ids = lint_ids(skill)
        self.assertEqual(ids.get("FM010"), "error")

    def test_description_multiline(self) -> None:
        md = (
            "---\nname: multi-desc\ndescription: >-\n  当用户需要检查格式时使用。\n  不用于其他任务。\n---\n\n"
            "# 标题\n\n内容一\n内容二\n内容三\n内容四\n内容五\n"
        )
        skill = write_raw_skill(self.tmp, "multi-desc", md)
        ids = lint_ids(skill)
        self.assertEqual(ids.get("FM008"), "warn")

    def test_missing_referenced_relative_path(self) -> None:
        body = GOOD_BODY.replace("scripts/check.py", "scripts/missing.py")
        skill = make_skill(self.tmp, body=body)
        ids = lint_ids(skill)
        self.assertEqual(ids.get("PATH001"), "error")

    def test_script_hardcoded_absolute_path(self) -> None:
        win_path = "C:" + "\\" + "Users" + "\\" + "alice" + "\\" + "data.txt"
        leaky = 'DATA = r"' + win_path + '"\n'
        skill = make_skill(self.tmp, files={"scripts/leaky.py": leaky})
        ids = lint_ids(skill)
        self.assertEqual(ids.get("PATH002"), "warn")

    def test_python_syntax_error(self) -> None:
        skill = make_skill(self.tmp, files={"scripts/broken.py": "def oops(:\n    pass\n"})
        ids = lint_ids(skill)
        self.assertEqual(ids.get("PY001"), "error")

    def test_secret_token_detected_and_masked(self) -> None:
        fake_token = "s" + "k-" + ("A" * 24)
        leaky = 'API_TOKEN = "' + fake_token + '"\n'
        skill = make_skill(self.tmp, files={"scripts/leaked.py": leaky})
        report = sl.lint_skill(skill, sl.LintOptions())
        ids = {f["rule_id"]: f["severity"] for f in report["findings"]}
        self.assertEqual(ids.get("SEC001"), "error")
        dumped = json.dumps(report, ensure_ascii=False)
        md = sl.render_skill_markdown(report, "error")
        self.assertNotIn(fake_token, dumped)
        self.assertNotIn(fake_token, md)
        self.assertIn("内容已隐藏", dumped)

    def test_email_and_phone_detected_and_masked(self) -> None:
        email_addr = "tester" + "@" + "mail-corp.cn"
        phone = "138" + "0013" + "8000"
        note = f"联系方式：{email_addr}\n备用电话：{phone}\n"
        skill = make_skill(self.tmp, files={"references/note.md": note})
        report = sl.lint_skill(skill, sl.LintOptions())
        ids = {f["rule_id"]: f["severity"] for f in report["findings"]}
        self.assertEqual(ids.get("SEC002"), "warn")
        self.assertEqual(ids.get("SEC003"), "warn")
        dumped = json.dumps(report, ensure_ascii=False)
        self.assertNotIn(email_addr, dumped)
        self.assertNotIn(phone, dumped)

    def test_missing_trigger_and_boundary_description(self) -> None:
        skill = make_skill(self.tmp, description="检查示例文件格式并输出报告，覆盖常见字段。")
        ids = lint_ids(skill)
        self.assertEqual(ids.get("TRIG001"), "warn")
        self.assertEqual(ids.get("TRIG002"), "warn")

    def test_non_stdlib_dependency_and_requirements(self) -> None:
        dep = "import requests\n\nprint(requests.__name__)\n"
        skill = make_skill(self.tmp, files={"scripts/dep.py": dep})
        ids = lint_ids(skill)
        self.assertEqual(ids.get("PORT002"), "warn")
        (skill / "requirements.txt").write_text("requests>=2.0\n", encoding="utf-8")
        ids2 = lint_ids(skill)
        self.assertEqual(ids2.get("PORT007"), "info")
        self.assertNotIn("PORT002", ids2)

    def test_open_without_encoding_flagged(self) -> None:
        module = "def load(p):\n    with open(p) as f:\n        return f.read()\n"
        skill = make_skill(self.tmp, files={"scripts/mod.py": module})
        ids = lint_ids(skill)
        self.assertEqual(ids.get("PORT006"), "info")
        self.assertEqual(ids.get("PY003"), "info")

    def test_unknown_script_not_run_by_default(self) -> None:
        side = 'from pathlib import Path\nPath("side-effect.txt").write_text("ran", encoding="utf-8")\n'
        skill = make_skill(self.tmp, files={"scripts/side.py": side})
        lint_ids(skill)
        marker = skill / "side-effect.txt"
        self.assertFalse(marker.exists(), "默认不应执行未知脚本")
        ids = lint_ids(skill, run_noargs=True)
        self.assertTrue(marker.exists(), "--run-noargs 应允许无参数直跑")
        self.assertEqual(ids.get("PY004"), "info")

    def test_cloud_large_file_and_unshipped_dirs(self) -> None:
        big = "x" * (1024 * 1024 + 16)
        skill = make_skill(self.tmp, files={"assets/big.txt": big})
        (skill / "output").mkdir()
        (skill / "output" / "local.md").write_text("local only\n", encoding="utf-8")
        ids = lint_ids(skill)
        self.assertEqual(ids.get("CLOUD002"), "warn")
        self.assertEqual(ids.get("CLOUD003"), "warn")

    def test_cloud_zip_limit_rule(self) -> None:
        skill = make_skill(self.tmp)
        with mock.patch.object(sl, "MAX_ZIP_BYTES", 16):
            report = sl.lint_skill(skill, sl.LintOptions())
        ids = {f["rule_id"]: f["severity"] for f in report["findings"]}
        self.assertEqual(ids.get("CLOUD001"), "error")

    def test_trigger_prompts_generated(self) -> None:
        skill = make_skill(self.tmp)
        report = sl.lint_skill(skill, sl.LintOptions())
        prompts = report["test_prompts"]
        self.assertTrue(prompts["should_trigger"])
        self.assertTrue(prompts["should_not_trigger"])
        self.assertEqual(len(prompts["boundary"]), 3)
        self.assertTrue(any("demo-skill" in p for p in prompts["should_trigger"]))
        joined_not = " ".join(prompts["should_not_trigger"])
        self.assertNotIn("未写明不触发边界", joined_not)

    def test_trigger_prompts_placeholder_when_no_boundary(self) -> None:
        prompts = sl.build_test_prompts("demo-skill", "检查文件格式并输出报告。")
        self.assertIn("未写明不触发边界", " ".join(prompts["should_not_trigger"]))

    def test_fallback_yaml_parser(self) -> None:
        data = sl._parse_simple_yaml('name: foo\ndescription: "bar: baz"\n')
        self.assertEqual(data["name"], "foo")
        self.assertEqual(data["description"], "bar: baz")
        with self.assertRaises(ValueError):
            sl._parse_simple_yaml("description: \"unterminated\n")

    def test_rules_registry_matches_reference(self) -> None:
        doc = (PROJECT_ROOT / "references" / "rules.md").read_text(encoding="utf-8")
        import re
        doc_ids = set(re.findall(r"\b(?:FM|NAME|PATH|PY|TEST|TRIG|PORT|CLOUD|SEC)\d{3}\b", doc))
        self.assertEqual(doc_ids, set(sl.RULES.keys()))
        for rule in sl.RULES.values():
            self.assertIn(rule.severity, ("error", "warn", "info"))

    def test_self_lint_has_zero_errors(self) -> None:
        report = sl.lint_skill(PROJECT_ROOT, sl.LintOptions())
        errors = [f for f in report["findings"] if f["severity"] == "error"]
        self.assertEqual(errors, [], errors)
        self.assertEqual(report["name"], "scix-skill-lint")


class SkillLintCLI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_cli_json_structure(self) -> None:
        skill = make_skill(self.tmp, dir_name="bohrium-demo", name="bohrium-demo")
        json_path = self.tmp / "report.json"
        proc = run_cli(str(skill), "--json", str(json_path), "--quiet")
        self.assertIn(proc.returncode, (0, 1), proc.stderr)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        data = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(data["tool"], "scix-skill-lint")
        self.assertIn("version", data)
        self.assertEqual(data["summary"]["skills"], 1)
        self.assertEqual(data["summary"]["verdict"], "pass")
        self.assertGreaterEqual(data["summary"]["warns"], 1)
        skill_entry = data["skills"][0]
        for key in ("name", "dir_name", "path", "counts", "package", "scripts", "test_prompts", "findings"):
            self.assertIn(key, skill_entry)
        finding = skill_entry["findings"][0]
        for key in ("rule_id", "severity", "file", "line", "location", "message", "suggestion"):
            self.assertIn(key, finding)
        self.assertIn("should_trigger", skill_entry["test_prompts"])
        self.assertIn("should_not_trigger", skill_entry["test_prompts"])
        self.assertIn("boundary", skill_entry["test_prompts"])
        self.assertIn("zip_bytes", skill_entry["package"])

    def test_out_dir_writes_per_skill_and_summary(self) -> None:
        good = make_skill(self.tmp, dir_name="good-skill")
        warn_skill = make_skill(self.tmp, dir_name="bohrium-demo", name="bohrium-demo")
        out_dir = self.tmp / "reports"
        proc = run_cli(str(good), str(warn_skill), "--out-dir", str(out_dir))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for name in ("good-skill", "bohrium-demo"):
            self.assertTrue((out_dir / f"{name}.lint.md").is_file())
            self.assertTrue((out_dir / f"{name}.lint.json").is_file())
        self.assertTrue((out_dir / "summary.md").is_file())
        self.assertTrue((out_dir / "summary.json").is_file())
        summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["summary"]["skills"], 2)
        self.assertEqual(summary["summary"]["verdict"], "pass")
        self.assertIn("PASS", proc.stdout)

    def test_exit_codes_and_fail_on(self) -> None:
        warn_skill = make_skill(self.tmp, extra_fm="version: 1.0.0\n")
        self.assertEqual(run_cli(str(warn_skill), "--quiet").returncode, 0)
        self.assertEqual(run_cli(str(warn_skill), "--quiet", "--fail-on", "warn").returncode, 1)
        self.assertEqual(run_cli(str(warn_skill), "--quiet", "--fail-on", "never").returncode, 0)

        err_skill = make_skill(self.tmp, dir_name="err-skill", body=GOOD_BODY.replace("scripts/check.py", "scripts/nope.py"))
        self.assertEqual(run_cli(str(err_skill), "--quiet").returncode, 1)
        self.assertEqual(run_cli(str(err_skill), "--quiet", "--fail-on", "never").returncode, 0)
        self.assertEqual(run_cli(str(err_skill), "--quiet", "--fail-on", "error").returncode, 1)

    def test_missing_directory_returns_2(self) -> None:
        proc = run_cli(str(self.tmp / "does-not-exist"))
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
