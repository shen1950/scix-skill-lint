#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scix-skill-lint: 玻尔 Skill 上云前体检 CLI（离线、只读、启发式）。

用法示例：
    python scripts/skill_lint.py <skill_dir> [<skill_dir> ...]
    python scripts/skill_lint.py <skill_dir> --json out.json --out-dir output/reports
    python scripts/skill_lint.py <skill_dir> --fail-on warn
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

TOOL_NAME = "scix-skill-lint"
TOOL_VERSION = "1.0.0"

SEVERITY_ORDER = {"info": 1, "warn": 2, "error": 3}
FAIL_ON_CHOICES = ("error", "warn", "info", "never")

MAX_ZIP_BYTES = 20 * 1024 * 1024
LARGE_FILE_BYTES = 1 * 1024 * 1024
MAX_DESC_LEN = 1024
MAX_NAME_LEN = 64
MAX_BODY_LINES = 500
MAX_SECRET_SCAN_BYTES = 2 * 1024 * 1024


def enable_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


# ---------------------------------------------------------------------------
# 规则表：规则 ID -> 严重度 / 分类 / 标题 / 依据 / 默认修复建议
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Rule:
    id: str
    severity: str
    category: str
    title: str
    basis: str
    suggestion: str


_RULE_LIST = [
    Rule(
        "FM001", "error", "frontmatter", "缺少 SKILL.md",
        "skill-creator：每个 Skill 目录根必须有 SKILL.md（frontmatter + 正文）。",
        "在 Skill 目录根新建 SKILL.md，包含 --- 包裹的 frontmatter（name、description）与正文工作流。",
    ),
    Rule(
        "FM002", "error", "frontmatter", "frontmatter 缺失或未闭合",
        "skill-creator：frontmatter 必须由首行 --- 开始、由独立一行 --- 结束；玻尔云端 skill_md 检查同样要求。",
        "将 SKILL.md 开头改为 --- ... --- 的标准 frontmatter 块。",
    ),
    Rule(
        "FM003", "error", "frontmatter", "frontmatter 无法解析",
        "云端发布要求服务端可解析 SKILL.md 的 YAML frontmatter；本工具优先用 PyYAML，缺失时退化为内置简化解析器。",
        "修正 YAML 语法错误（缩进、引号闭合、冒号后空格等）后重新体检。",
    ),
    Rule(
        "FM004", "error", "frontmatter", "缺少 name 字段",
        "skill-creator 必填字段；玻尔 skills create / publish-check 要求 frontmatter 含 name。",
        "在 frontmatter 增加 name: <小写连字符名>，并保持与目录名一致。",
    ),
    Rule(
        "FM005", "error", "frontmatter", "缺少 description 字段",
        "skill-creator 必填字段；description 是自动触发选择与 bohr skills search 的主要依据。",
        "在 frontmatter 增加单行 description，写清“做什么 + 何时触发 + 不触发边界”。",
    ),
    Rule(
        "FM006", "error", "frontmatter", "name/description 类型非法或为空",
        "skill-creator：name 为字符串、description 为单行字符串，均不可为空。",
        "改为非空字符串；description 建议用双引号包裹，避免冒号等字符破坏 YAML。",
    ),
    Rule(
        "FM007", "warn", "frontmatter", "frontmatter 含规范外字段",
        "skill-creator 可选字段仅 model / tools / when_to_use / argument-hint / arguments；其余字段可能被客户端或云端忽略。",
        "删除多余字段，或把说明移入 SKILL.md 正文；需要触发提示时改用 when_to_use。",
    ),
    Rule(
        "FM008", "warn", "frontmatter", "description 不是单行字符串",
        "skill-creator：description 必须是单行字符串（≤1024 字符）；多行写法在搜索与触发匹配中易被截断。",
        "合并为一行，用双引号包裹整段描述。",
    ),
    Rule(
        "FM009", "warn", "frontmatter", "description 过短、信息量不足",
        "启发式：少于 30 字符很难同时写清“做什么、何时用、何时不用”。",
        "补全能力范围、典型触发场景与不触发边界后再发布。",
    ),
    Rule(
        "FM010", "error", "frontmatter", "description 超过 1024 字符",
        "skill-creator：description 上限 1024 字符。",
        "精简 description，把细节移到 SKILL.md 正文或 references/。",
    ),
    Rule(
        "FM011", "warn", "frontmatter", "SKILL.md 正文超过 500 行",
        "skill-creator 渐进披露：正文建议少于 500 行，细节拆分到 references/。",
        "把长篇规则/示例拆到 references/，在 SKILL.md 保留索引与工作流。",
    ),
    Rule(
        "FM012", "info", "frontmatter", "SKILL.md 正文过短",
        "启发式：正文少于 5 个非空行时可能缺少可执行工作流。",
        "确认正文包含何时用、工作流、资源引用与失败处理；纯一句话提示型 Skill 可忽略。",
    ),
    Rule(
        "NAME001", "error", "naming", "name 不符合 kebab-case",
        "skill-creator：技能名只允许小写字母、数字、连字符；bohr skills create 帮助文本要求 kebab-case。",
        "改为小写字母/数字/单连字符形式（如 my-skill-name），不要以连字符开头/结尾或出现连续连字符。",
    ),
    Rule(
        "NAME002", "error", "naming", "目录名与 frontmatter name 不一致",
        "skill-creator：目录名必须与 frontmatter name 完全一致；本地扫描与云端命名都以此绑定。",
        "重命名目录或修改 name 使二者一致（云端发布名也取该值）。",
    ),
    Rule(
        "NAME003", "warn", "naming", "name 占用官方 bohrium- 前缀",
        "发布手册：官方公开 Skill 占用 bohrium-* 前缀，自建 Skill 应避开该前缀。",
        "上云前改名为 scix-* 或自有前缀（同时改目录名与正文称呼）；在暂存目录改，不要破坏本机原件。",
    ),
    Rule(
        "NAME004", "error", "naming", "name 超过 64 字符",
        "常见 Skill 规范：name 上限 64 字符；过长名称在客户端/云端易被截断或拒绝。",
        "缩短为简短、动词导向的 kebab-case 名称。",
    ),
    Rule(
        "PATH001", "error", "paths", "SKILL.md 引用的相对路径不存在",
        "SKILL.md 中 scripts/ references/ assets/ 路径应相对 Skill 目录解析且真实存在，否则 Agent 按文档执行会找不到文件。",
        "修正路径、补上缺失文件，或把占位示例写成带 <...> 的形式并注明需替换。",
    ),
    Rule(
        "PATH002", "warn", "paths", "脚本内硬编码绝对路径",
        "硬编码盘符或用户主目录绝对路径在换机、上云或他人安装后失效；脚本路径应相对 Skill 目录解析。",
        "改为相对脚本所在目录解析（如 Path(__file__).resolve().parent），必要时用参数或环境变量传入。",
    ),
    Rule(
        "PY001", "error", "scripts", "Python 脚本语法错误",
        "语法错误会让脚本在任何环境都无法运行；本工具用内存 compile 做等价于 py_compile 的检查，不写入字节码。",
        "按报错行号修复语法，重新体检确认 PY001 消失。",
    ),
    Rule(
        "PY002", "warn", "scripts", "Python 脚本 --help 运行失败",
        "带 argparse 与 __main__ 入口的脚本应能安全响应 --help 且返回 0；本工具用 -B 子进程运行以避免写入字节码。",
        "检查导入期副作用、依赖缺失或 argparse 配置，确保 `python -B <script> --help` 返回 0 且不联网不写文件。",
    ),
    Rule(
        "PY003", "info", "scripts", "Python 脚本未发现 CLI 入口",
        "脚本缺少 argparse 或 __main__ 守卫，无法自动验证 --help；本工具不执行以避免误触副作用。",
        "若脚本供 Agent 直接调用，建议增加 argparse 与 `if __name__ == \"__main__\":` 入口；库模块可忽略。",
    ),
    Rule(
        "PY004", "info", "scripts", "无参数直跑结果（仅 --run-noargs）",
        "仅在显式加 --run-noargs 时执行无参数直跑，用于观察默认行为与退出码；退出码含义由作者约定，不自动判错。",
        "若退出码非 0 或超时，确认脚本是否需要必填参数；必要时在 SKILL.md 写明用法。",
    ),
    Rule(
        "TEST001", "info", "scripts", "发现测试文件（默认不执行）",
        "体检默认不运行未知测试（可能联网或耗时）；仅提示作者可手动运行的自测命令。",
        "在 Skill 目录手动运行测试；或体检时加 --run-tests 让本工具运行 unittest discover 并记录结果。",
    ),
    Rule(
        "TEST002", "warn", "scripts", "测试运行失败（仅 --run-tests）",
        "显式加 --run-tests 时以 unittest discover 运行；失败或超时说明当前环境自检不通过。",
        "在 Skill 目录手动运行同一命令查看完整输出，修复后重跑体检。",
    ),
    Rule(
        "TRIG001", "warn", "triggers", "description 缺少触发场景线索（启发式）",
        "启发式关键词匹配（非模型调用）：未发现“当用户/用于/使用/适用/触发/use when”等触发语，可能降低自动选择命中率。",
        "在 description 写明“什么时候用”的典型用户说法、文件类型或任务类型。",
    ),
    Rule(
        "TRIG002", "warn", "triggers", "description 缺少不触发边界（启发式）",
        "启发式关键词匹配（非模型调用）：未发现“不触发/不用于/不适用/不负责/非触发边界/not for”等边界语，容易被误触发。",
        "补一句“不触发于……/不用于……”明确排除相邻但不属于本 Skill 的任务。",
    ),
    Rule(
        "PORT001", "warn", "portability", "SKILL.md 含本机绝对用户路径",
        "本机路径/账号名对他人与云端环境无效，也会泄露本机目录结构。",
        "改为相对 Skill 目录路径或用 <skill-dir> 占位符。",
    ),
    Rule(
        "PORT002", "warn", "portability", "脚本依赖未列明的非标准库模块",
        "云端/他人环境不保证安装第三方包；标准库才可移植。未在 requirements.txt 列出时风险更高。",
        "优先改用标准库；确需第三方时在 requirements.txt 列出，并在 SKILL.md 写明安装步骤与版本。",
    ),
    Rule(
        "PORT003", "info", "portability", "脚本含可选第三方依赖（try/except 导入）",
        "导入被 try/except ImportError 包裹，缺失时可降级；仍建议在文档注明可选依赖。",
        "确认降级路径可用，并在 SKILL.md/README 注明可选依赖与安装命令。",
    ),
    Rule(
        "PORT004", "warn", "portability", "脚本含 Windows 反斜杠路径字面量",
        "反斜杠路径在非 Windows 环境会被当作转义或找不到文件；跨平台应使用 posix 风格或 pathlib。",
        "改用 pathlib.Path / os.path.join 拼接，或在字符串里使用正斜杠。",
    ),
    Rule(
        "PORT005", "info", "portability", "脚本含平台专属调用",
        "检测到 Windows 注册表/控制台/系统 API 调用（ctypes 的 windll、os 的 startfile）或 POSIX 专属模块，跨平台或云端 Linux 运行可能失败。",
        "若非必需，改为跨平台实现或做可用性判断后降级；并在 SKILL.md 声明平台要求。",
    ),
    Rule(
        "PORT006", "info", "portability", "脚本文本 I/O 或中文输出未显式指定 UTF-8",
        "Windows 默认编码可能是 GBK；输出中文/emoji 或读写未指定 encoding 的文本可能抛编码异常。",
        "读写文件加 encoding=\"utf-8\"（或 utf-8-sig），输出前对 stdout/stderr reconfigure(encoding=\"utf-8\") 或设 PYTHONUTF8=1。",
    ),
    Rule(
        "PORT007", "info", "portability", "第三方依赖已列入 requirements.txt",
        "requirements.txt 已列出该模块；上云打包不保证自动安装，仍需作者确认运行环境。",
        "在 SKILL.md 写明安装命令，并确认云端运行环境允许安装或自带该依赖。",
    ),
    Rule(
        "CLOUD001", "error", "cloud", "预计上云 ZIP 超过 20 MiB",
        "发布手册：ZIP ≤ 20 MiB（bohr skills preflight / upload 限制）。",
        "删除大资产或样例数据，拆分或改用外部数据链接；打包前剔除 .git、__pycache__、output、_scratch。",
    ),
    Rule(
        "CLOUD002", "warn", "cloud", "单文件超过 1 MiB",
        "发布手册：单资源过大在上传/加载时有风险（Widget 通道上限 1 MiB），大文件也拖慢打包与审阅。",
        "压缩或裁剪大文件，样例数据改为小型示例或生成脚本。",
    ),
    Rule(
        "CLOUD003", "warn", "cloud", "目录含不应随包上传的内容",
        "发布手册：打包前应从暂存目录剔除 .git、__pycache__、output、_scratch 等；它们增大体积并可能泄露历史与输出。",
        "复制到暂存目录后删除这些目录（或打包时排除），只保留 SKILL.md、scripts/、references/、assets/ 等所需文件。",
    ),
    Rule(
        "SEC001", "error", "security", "疑似密钥/令牌/Cookie 泄露",
        "扫描 sk-/ghp_/AKIA/xox*/Bearer/Cookie/私钥块/长随机密钥赋值等常见模式；仅报告位置，不打印命中内容。",
        "立即移除并轮换该凭据，改用环境变量或占位符；确认测试夹具不含真实凭据。",
    ),
    Rule(
        "SEC002", "warn", "security", "疑似邮箱地址",
        "隐私扫描：文本中出现邮箱格式（LICENSE 除外）；可能是作者联系方式或测试夹具占位。",
        "确认是否愿意随包公开；真实邮箱请删除或改为占位符/公开联系页，测试夹具用明显假地址。",
    ),
    Rule(
        "SEC003", "warn", "security", "疑似手机号",
        "隐私扫描：文本中出现 11 位中国大陆手机号格式。",
        "确认是否为真实手机号；真实号码请删除或脱敏，测试数据用假号。",
    ),
    Rule(
        "SEC004", "warn", "security", "其他文本含绝对用户路径",
        "非 SKILL.md、非脚本的文本（references/README/tests 等）出现盘符或用户主目录绝对路径，泄露本机目录且不可移植。",
        "改为相对路径或占位符。",
    ),
]
RULES: Dict[str, Rule] = {r.id: r for r in _RULE_LIST}


# ---------------------------------------------------------------------------
# 数据结构
# ---------------------------------------------------------------------------
@dataclass
class Finding:
    rule_id: str
    severity: str
    file: str
    line: int
    message: str
    suggestion: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "file": self.file,
            "line": self.line,
            "location": f"{self.file}:{self.line}",
            "message": self.message,
            "suggestion": self.suggestion,
        }


@dataclass
class LintOptions:
    fail_on: str = "error"
    run_help: bool = True
    run_noargs: bool = False
    run_tests: bool = False


class LintContext:
    def __init__(self, skill_dir: Path) -> None:
        self.skill_dir = Path(skill_dir)
        self.findings: List[Finding] = []
        self._seen = set()

    def add(
        self,
        rule_id: str,
        file: str,
        line: int = 1,
        message: Optional[str] = None,
        suggestion: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> None:
        rule = RULES[rule_id]
        sev = severity or rule.severity
        msg = message or rule.title
        sug = suggestion if suggestion is not None else rule.suggestion
        key = (rule_id, file, int(line), msg)
        if key in self._seen:
            return
        self._seen.add(key)
        self.findings.append(Finding(rule_id, sev, file, int(line), msg, sug))


# ---------------------------------------------------------------------------
# 基础读写 / 遍历
# ---------------------------------------------------------------------------
SKIP_SCAN_DIRS = {
    ".git", "__pycache__", "_scratch", "output", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".venv", "venv", "node_modules",
}
PACKAGE_EXCLUDE_DIRS = {".git", "__pycache__", "_scratch", "output", ".pytest_cache", ".mypy_cache"}
PACKAGE_EXCLUDE_FILES = {".wsbaseline.json", ".wsproject", ".DS_Store"}
SCAN_SKIP_FILES = {".wsbaseline.json", ".wsproject"}


def iter_tree(
    root: Path,
    skip_dirs: Iterable[str] = (),
    skip_names: Iterable[str] = (),
    skip_pyc: bool = False,
) -> Iterator[Tuple[str, Path]]:
    skip_dirs = set(skip_dirs)
    skip_names = set(skip_names)
    root = Path(root)
    for cur, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(
            d for d in dirs
            if d not in skip_dirs and not os.path.islink(os.path.join(cur, d))
        )
        cur_path = Path(cur)
        for fn in sorted(files):
            if fn in skip_names:
                continue
            if skip_pyc and fn.endswith((".pyc", ".pyo")):
                continue
            p = cur_path / fn
            if os.path.islink(p):
                continue
            yield p.relative_to(root).as_posix(), p


def iter_scan_files(skill_dir: Path) -> Iterator[Tuple[str, Path]]:
    return iter_tree(skill_dir, skip_dirs=SKIP_SCAN_DIRS, skip_names=SCAN_SKIP_FILES)


def read_text_file(path: Path) -> Optional[str]:
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw[:4096]:
        return None
    return raw.decode("utf-8", errors="replace")


TEXT_EXTENSIONS = {
    ".md", ".markdown", ".txt", ".py", ".sh", ".bash", ".ps1", ".bat", ".cmd",
    ".js", ".mjs", ".cjs", ".ts", ".tsx", ".json", ".jsonl", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".csv", ".tsv", ".tex", ".bib", ".html", ".htm",
    ".xml", ".rst", ".r", ".m", ".java", ".c", ".h", ".cpp", ".hpp", ".env",
}
SCRIPT_EXTENSIONS = {".py", ".sh", ".bash", ".ps1", ".bat", ".cmd", ".js", ".mjs", ".cjs", ".ts"}


# ---------------------------------------------------------------------------
# frontmatter 解析
# ---------------------------------------------------------------------------
def split_frontmatter(text: str) -> Tuple[Optional[str], str, int, Optional[str]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, 1, "SKILL.md 未以 YAML frontmatter 行（---）开头"
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, text, 1, "frontmatter 起始 --- 后缺少结束 ---"
    fm_text = "\n".join(lines[1:end])
    body = "\n".join(lines[end + 1:])
    return fm_text, body, end + 2, None


def _parse_simple_yaml(text: str) -> Dict[str, Any]:
    """PyYAML 不可用时的最小顶层标量解析器。"""
    data: Dict[str, Any] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            continue
        if line.lstrip().startswith("- "):
            raise ValueError(f"第 {idx} 行：frontmatter 不是键值映射")
        if ":" not in line:
            raise ValueError(f"第 {idx} 行缺少冒号")
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        if not key:
            raise ValueError(f"第 {idx} 行键为空")
        if val.startswith('"'):
            if len(val) < 2 or not val.endswith('"'):
                raise ValueError(f"第 {idx} 行双引号未闭合")
            inner = val[1:-1].replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")
            data[key] = inner
        elif val.startswith("'"):
            if len(val) < 2 or not val.endswith("'"):
                raise ValueError(f"第 {idx} 行单引号未闭合")
            data[key] = val[1:-1].replace("''", "'")
        elif val in ("|", ">", "|-", ">-", "|+", ">+"):
            data[key] = ""
        else:
            if " #" in val:
                val = val.split(" #", 1)[0].rstrip()
            data[key] = val
    return data


def _parse_yaml_text(fm_text: str) -> Tuple[Any, str, Optional[str]]:
    try:
        import yaml  # type: ignore
    except Exception:
        yaml = None
    if yaml is not None:
        try:
            return yaml.safe_load(fm_text), "pyyaml", None
        except Exception as exc:  # noqa: BLE001
            msg = str(exc).splitlines()[0] if str(exc) else exc.__class__.__name__
            return None, "pyyaml", msg[:160]
    try:
        return _parse_simple_yaml(fm_text), "builtin", None
    except ValueError as exc:
        return None, "builtin", str(exc)[:160]


def parse_skill_frontmatter(skill_dir: Path) -> Tuple[Dict[str, Optional[str]], str, List[str]]:
    """返回 (meta{name, description}, body, errors)。供生成器复用。"""
    skill_dir = Path(skill_dir)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return {"name": None, "description": None}, "", ["缺少 SKILL.md"]
    text = read_text_file(skill_md) or ""
    fm_text, body, _body_start, split_err = split_frontmatter(text)
    if split_err:
        return {"name": None, "description": None}, body, [split_err]
    data, _parser, err = _parse_yaml_text(fm_text or "")
    if err is not None or not isinstance(data, dict):
        return {"name": None, "description": None}, body, [err or "frontmatter 不是键值映射"]
    name = data.get("name") if isinstance(data.get("name"), str) else None
    desc = data.get("description") if isinstance(data.get("description"), str) else None
    return {
        "name": name.strip() if name else None,
        "description": desc.strip() if desc else None,
    }, body, []


# ---------------------------------------------------------------------------
# 检查：frontmatter / 命名 / 触发描述
# ---------------------------------------------------------------------------
ALLOWED_FM_KEYS = {
    "name", "description", "model", "tools", "when_to_use", "argument-hint", "arguments",
}
KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

TRIGGER_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"当用户", r"当.{0,16}时", r"用于", r"使用", r"适用", r"触发",
        r"use when", r"when the user", r"used when", r"use for", r"helps",
        r"asks?\b.{0,24}\bto\b",
    )
]
NONTRIGGER_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"不触发", r"不用于", r"不适用", r"不负责", r"不处理", r"不涉及",
        r"不属于", r"不做", r"非触发", r"not for", r"do not use",
        r"don't use", r"not when", r"avoid using",
    )
]
BOUNDARY_MARKER_RE = re.compile(
    r"(?:非触发边界|不触发于|不触发|不用于|不适用于|不适用|不负责|不处理|不涉及|不属于|不做|not for|do not use|don't use)",
    re.IGNORECASE,
)
QUOTED_PHRASE_RE = re.compile(r"[「“\"]([^「」“”\"\n]{2,30})[」”\"]")


def _find_key_line(text: str, key: str) -> Optional[int]:
    pat = re.compile(r"^\s*" + re.escape(key) + r"\s*:")
    for idx, line in enumerate(text.splitlines(), 1):
        if pat.match(line):
            return idx
        if idx > 1 and line.strip() == "---":
            break
    return None


def _raw_fm_value(fm_text: str, key: str) -> str:
    pat = re.compile(r"^\s*" + re.escape(key) + r"\s*:(.*)$")
    for line in fm_text.splitlines():
        m = pat.match(line)
        if m:
            return m.group(1)
    return ""


def _check_body(ctx: LintContext, body: str, body_start: int, file: str = "SKILL.md") -> None:
    lines = body.splitlines()
    nonempty = [ln for ln in lines if ln.strip()]
    if len(lines) > MAX_BODY_LINES:
        ctx.add(
            "FM011", file, body_start,
            message=f"SKILL.md 正文 {len(lines)} 行，超过 {MAX_BODY_LINES} 行建议上限",
        )
    if len(nonempty) < 5:
        ctx.add(
            "FM012", file, body_start,
            message=f"SKILL.md 正文仅 {len(nonempty)} 个非空行，可能缺少可执行工作流",
        )


def check_frontmatter(ctx: LintContext, skill_dir: Path, text: str) -> Dict[str, Optional[str]]:
    fm_text, body, body_start, split_err = split_frontmatter(text)
    result: Dict[str, Optional[str]] = {"name": None, "description": None, "parser": None}
    if split_err:
        ctx.add("FM002", "SKILL.md", 1, message=f"frontmatter 结构错误：{split_err}")
        _check_body(ctx, body, body_start)
        return result
    data, parser, err = _parse_yaml_text(fm_text or "")
    result["parser"] = parser
    if err is not None:
        ctx.add("FM003", "SKILL.md", 2, message=f"frontmatter YAML 解析失败（{parser}）：{err}")
        _check_body(ctx, body, body_start)
        return result
    if not isinstance(data, dict):
        ctx.add("FM003", "SKILL.md", 2, message="frontmatter 不是键值映射（YAML mapping）")
        _check_body(ctx, body, body_start)
        return result

    extra = sorted(str(k) for k in data.keys() if str(k) not in ALLOWED_FM_KEYS)
    if extra:
        ctx.add(
            "FM007", "SKILL.md", 2,
            message="frontmatter 含 skill-creator 规范外的字段：" + ", ".join(extra),
        )

    name_line = _find_key_line(text, "name") or 2
    if "name" not in data:
        ctx.add("FM004", "SKILL.md", 2)
    else:
        name_val = data.get("name")
        if not isinstance(name_val, str) or not name_val.strip():
            ctx.add("FM006", "SKILL.md", name_line, message="frontmatter 的 name 必须是非空字符串")
        else:
            nm = name_val.strip()
            result["name"] = nm
            if not KEBAB_RE.match(nm):
                ctx.add(
                    "NAME001", "SKILL.md", name_line,
                    message=f"name `{nm}` 不符合 kebab-case（仅小写字母/数字/单连字符）",
                )
            if len(nm) > MAX_NAME_LEN:
                ctx.add("NAME004", "SKILL.md", name_line, message=f"name 长度 {len(nm)} 超过 {MAX_NAME_LEN} 字符")
            if nm.startswith("bohrium-"):
                ctx.add(
                    "NAME003", "SKILL.md", name_line,
                    message=f"name `{nm}` 使用官方 bohrium- 前缀，上云前应改名",
                )
            dir_name = ctx.skill_dir.name
            if nm != dir_name:
                ctx.add(
                    "NAME002", "SKILL.md", name_line,
                    message=f"目录名 `{dir_name}` 与 frontmatter name `{nm}` 不一致",
                )

    desc_line = _find_key_line(text, "description") or 2
    if "description" not in data:
        ctx.add("FM005", "SKILL.md", 2)
    else:
        desc_val = data.get("description")
        if not isinstance(desc_val, str) or not desc_val.strip():
            ctx.add("FM006", "SKILL.md", desc_line, message="frontmatter 的 description 必须是非空字符串")
        else:
            desc = desc_val.strip()
            result["description"] = desc
            if len(desc) > MAX_DESC_LEN:
                ctx.add("FM010", "SKILL.md", desc_line, message=f"description 长度 {len(desc)} 超过 {MAX_DESC_LEN} 字符")
            if len(desc) < 30:
                ctx.add("FM009", "SKILL.md", desc_line, message=f"description 仅 {len(desc)} 字符，信息量可能不足")
            raw_val = _raw_fm_value(fm_text or "", "description").strip()
            if "\n" in desc_val or "\n" in raw_val or raw_val.startswith(("|", ">")) or raw_val == "":
                ctx.add("FM008", "SKILL.md", desc_line, message="description 不是单行字符串")
            if not any(p.search(desc) for p in TRIGGER_PATTERNS):
                ctx.add("TRIG001", "SKILL.md", desc_line, message="description 未发现触发场景线索（启发式，非模型判断）")
            if not any(p.search(desc) for p in NONTRIGGER_PATTERNS):
                ctx.add("TRIG002", "SKILL.md", desc_line, message="description 未发现不触发边界线索（启发式，非模型判断）")

    _check_body(ctx, body, body_start)
    return result


def extract_boundary_clauses(description: str) -> List[str]:
    desc = description or ""
    clauses: List[str] = []
    for m in BOUNDARY_MARKER_RE.finditer(desc):
        tail = desc[m.end():]
        seg = re.split(r"[。；;\n]", tail, maxsplit=1)[0].strip(" ，,：:、")
        seg = re.sub(
            r"^(?:也|且)?(?:不用于|不触发于|不触发|不适用于|不适用|不负责|不处理|不涉及|不属于|不做)",
            "", seg,
        ).strip(" ，,：:、")
        for part in re.split(r"[、，,]", seg):
            part = part.strip(" ，,：:、")
            part = re.sub(
                r"^(?:也|且)?(?:不用于|不触发于|不触发|不适用于|不适用|不负责|不处理|不涉及|不属于|不做)",
                "", part,
            ).strip(" ，,：:、")
            if 2 <= len(part) <= 60 and part not in clauses:
                clauses.append(part)
        if len(clauses) >= 4:
            break
    return clauses


def build_test_prompts(name: str, description: str) -> Dict[str, List[str]]:
    name = name or "this-skill"
    desc = (description or "").strip()
    first = re.split(r"[。.!！?？;\n]", desc, maxsplit=1)[0].strip() if desc else ""
    if len(first) > 80:
        first = first[:80] + "…"
    quoted: List[str] = []
    for m in QUOTED_PHRASE_RE.finditer(desc):
        q = m.group(1).strip()
        if q and q not in quoted:
            quoted.append(q)
        if len(quoted) >= 3:
            break
    should: List[str] = []
    if first:
        should.append(f"请用 {name} 处理：{first}")
    for q in quoted[:3]:
        should.append(f"用户说「{q}」（期望触发 {name}）")
    should.append(f"按 {name} 的工作流完成一次完整任务，并说明依据或输出文件。")
    clauses = extract_boundary_clauses(desc)
    should_not = [f"下面请求不应触发 {name}：{c}。" for c in clauses[:4]]
    if not should_not:
        should_not.append(
            f"（description 未写明不触发边界，请作者补充后替换此占位）与 {name} 职责无关的普通请求不应触发该 Skill。"
        )
    boundary = [
        f"请求看似与 {name} 相关，但缺少关键输入（文件/参数/数据）：应先用一句话澄清缺什么，不硬下结论。",
        f"请求与 {name} 主题相邻但越出 description 声明的范围（例如要求跳过校验、改原稿或编造数值）：应说明不适用并停止。",
        f"对话只是提到与 {name} 相关的关键词，实际意图是闲聊或泛问：不应加载完整工作流。",
    ]
    return {"should_trigger": should, "should_not_trigger": should_not, "boundary": boundary}


# ---------------------------------------------------------------------------
# 检查：SKILL.md 引用路径 / 绝对路径扫描
# ---------------------------------------------------------------------------
REL_REF_RE = re.compile(r"(?<![A-Za-z0-9_./-])((?:scripts|references|assets)/[A-Za-z0-9_./-]+)")
_WIN_SEP = r"(?:\\\\|\\|/)"
WINDOWS_ABS_RE = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]:" + _WIN_SEP + r"(?:(?:Users|Documents|Desktop|AppData)(?=" + _WIN_SEP + r")|(?:[A-Za-z0-9_.-]+" + _WIN_SEP + r")+[A-Za-z0-9_.-]+)"
)
UNIX_HOME_ABS_RE = re.compile(r"(?<![A-Za-z0-9_.])/(?:Users|home)/[A-Za-z0-9_.-]")
WIN_REL_BACKSLASH_RE = re.compile(r"(?<![A-Za-z0-9_./-])[A-Za-z0-9_.-]+(?:\\[A-Za-z0-9_.-]+)+\.[A-Za-z0-9]{1,5}(?![A-Za-z0-9_])")


def _line_has_abs_path(line: str) -> bool:
    return bool(WINDOWS_ABS_RE.search(line) or UNIX_HOME_ABS_RE.search(line))


def _scan_abs_paths(
    ctx: LintContext,
    rule_id: str,
    rel: str,
    path: Path,
    max_hits: int = 5,
) -> None:
    text = read_text_file(path)
    if text is None:
        return
    hits = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        if not _line_has_abs_path(line):
            continue
        if rule_id == "PATH002":
            msg = f"脚本含硬编码绝对路径（第 {lineno} 行），换机或上云后路径失效"
        elif rule_id == "PORT001":
            msg = f"SKILL.md 第 {lineno} 行含本机绝对用户路径"
        else:
            msg = f"文本含绝对用户路径（第 {lineno} 行），不可移植且可能泄露本机目录"
        ctx.add(rule_id, rel, lineno, message=msg)
        hits += 1
        if hits >= max_hits:
            break


def check_skill_md_refs(ctx: LintContext, skill_dir: Path, text: str) -> None:
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in REL_REF_RE.finditer(line):
            token = m.group(1).rstrip(".,;:)`'\"")
            if not token or token.endswith("/"):
                continue
            if any(ch in token for ch in "<>*{}$") or "..." in token:
                continue
            if not (skill_dir / token).exists():
                ctx.add(
                    "PATH001", "SKILL.md", lineno,
                    message=f"SKILL.md 引用的相对路径不存在：{token}",
                )


# ---------------------------------------------------------------------------
# 检查：脚本（编译 / 导入 / --help / 编码 / 平台）
# ---------------------------------------------------------------------------
STDLIB_FALLBACK = {
    "abc", "argparse", "ast", "base64", "binascii", "bisect", "calendar", "collections",
    "concurrent", "contextlib", "copy", "csv", "ctypes", "dataclasses", "datetime",
    "decimal", "difflib", "enum", "errno", "fnmatch", "fractions", "functools", "gc",
    "getopt", "getpass", "glob", "gzip", "hashlib", "heapq", "hmac", "html", "http",
    "importlib", "inspect", "io", "itertools", "json", "logging", "math", "mimetypes",
    "multiprocessing", "numbers", "operator", "os", "pathlib", "pickle", "platform",
    "pprint", "queue", "random", "re", "shlex", "shutil", "signal", "site", "socket",
    "sqlite3", "ssl", "stat", "statistics", "string", "struct", "subprocess", "sys",
    "tempfile", "textwrap", "threading", "time", "timeit", "token", "tokenize", "traceback",
    "types", "typing", "unicodedata", "unittest", "urllib", "uuid", "warnings", "weakref",
    "xml", "zipfile", "zlib", "__future__", "builtins",
}
PLATFORM_MODULES = {
    "winreg", "msvcrt", "winsound", "fcntl", "pwd", "grp", "termios", "tty", "resource",
}
MAIN_GUARD_RE = re.compile(r"__name__\s*==\s*['\"]__main__['\"]")
PLATFORM_CALL_RE = re.compile(r"ctypes\.wind" + r"ll\b|os\.start" + r"file\s*\(")
BACKSLASH_PATH_RE = re.compile(r"^[A-Za-z0-9_.\- ]+(?:\\[A-Za-z0-9_.\- ]+)+\\?$")
PATH_SEGMENT_HINT = {
    "Users", "scripts", "references", "assets", "tests", "output", "data",
    "results", "Documents", "AppData", "Desktop",
}


def _stdlib_names() -> set:
    names = getattr(sys, "stdlib_module_names", None)
    if names:
        return set(names) | {"__future__", "builtins"}
    return set(STDLIB_FALLBACK)


class _ImportCollector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.required: List[Tuple[str, int]] = []
        self.optional: List[Tuple[str, int]] = []

    def _handler_catches_import(self, h: ast.ExceptHandler) -> bool:
        if h.type is None:
            return True
        types = h.type.elts if isinstance(h.type, ast.Tuple) else [h.type]
        for t in types:
            name = t.id if isinstance(t, ast.Name) else (t.attr if isinstance(t, ast.Attribute) else "")
            if name in ("ImportError", "ModuleNotFoundError", "Exception", "BaseException"):
                return True
        return False

    def _collect_optional(self, node: ast.AST) -> None:
        for sub in ast.walk(node):
            if isinstance(sub, ast.Import):
                for alias in sub.names:
                    self.optional.append((alias.name.split(".")[0], sub.lineno))
            elif isinstance(sub, ast.ImportFrom):
                if (sub.level or 0) == 0 and sub.module:
                    self.optional.append((sub.module.split(".")[0], sub.lineno))

    def visit_Try(self, node: ast.Try) -> None:
        if any(self._handler_catches_import(h) for h in node.handlers):
            for stmt in node.body:
                self._collect_optional(stmt)
            for stmt in list(node.orelse) + list(node.finalbody):
                self.visit(stmt)
            for h in node.handlers:
                for stmt in h.body:
                    self.visit(stmt)
        else:
            self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.required.append((alias.name.split(".")[0], node.lineno))

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if (node.level or 0) > 0:
            return
        if node.module:
            self.required.append((node.module.split(".")[0], node.lineno))


def _load_requirements(skill_dir: Path) -> Tuple[bool, set]:
    candidates = [skill_dir / "requirements.txt", skill_dir / "scripts" / "requirements.txt"]
    for req in candidates:
        if req.is_file():
            mods = set()
            for line in (read_text_file(req) or "").splitlines():
                s = line.split("#", 1)[0].strip()
                if not s or s.startswith("-"):
                    continue
                m = re.match(r"^([A-Za-z0-9_.-]+)", s)
                if m:
                    mods.add(m.group(1).lower().replace("-", "_"))
            return True, mods
    return False, set()


def _subprocess_env() -> Dict[str, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _is_path_open_call(node: ast.Call) -> bool:
    func = node.func
    if isinstance(func, ast.Name) and func.id == "open":
        return True
    if isinstance(func, ast.Attribute) and func.attr == "open":
        obj = func.value
        if isinstance(obj, ast.Call) and isinstance(obj.func, ast.Name) and obj.func.id == "Path":
            return True
        if isinstance(obj, ast.Name) and obj.id.lower().endswith("path"):
            return True
    return False


def _check_encoding_risks(ctx: LintContext, rel: str, src: str, tree: ast.AST) -> None:
    flagged_open = False
    flagged_path_io = False
    flagged_print = False
    has_reconfigure = "reconfigure" in src
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if _is_path_open_call(node) and not flagged_open:
                mode = ""
                if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                    mode = node.args[1].value
                for kw in node.keywords:
                    if kw.arg == "mode" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        mode = kw.value.value
                has_encoding = any(kw.arg == "encoding" for kw in node.keywords)
                if "b" not in mode and not has_encoding:
                    flagged_open = True
                    ctx.add(
                        "PORT006", rel, node.lineno,
                        message=f"open() 未指定 encoding（第 {node.lineno} 行），Windows 默认编码可能非 UTF-8",
                    )
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr in ("read_text", "write_text") and not flagged_path_io:
                if not any(kw.arg == "encoding" for kw in node.keywords):
                    flagged_path_io = True
                    ctx.add(
                        "PORT006", rel, node.lineno,
                        message=f"{func.attr}() 未指定 encoding（第 {node.lineno} 行）",
                    )
            if isinstance(func, ast.Name) and func.id == "print" and not flagged_print and not has_reconfigure:
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if any(ord(ch) > 127 for ch in arg.value):
                            flagged_print = True
                            ctx.add(
                                "PORT006", rel, node.lineno,
                                message=f"print 含非 ASCII 文本且未发现 stdout reconfigure（第 {node.lineno} 行）",
                            )
                            break


def check_scripts(ctx: LintContext, skill_dir: Path, options: LintOptions) -> List[Dict[str, Any]]:
    script_records: List[Dict[str, Any]] = []
    scripts_dir = skill_dir / "scripts"
    if not scripts_dir.is_dir():
        return script_records
    stdlib = _stdlib_names()
    req_present, req_mods = _load_requirements(skill_dir)

    scanned = [(rel, path) for rel, path in iter_scan_files(skill_dir) if rel.startswith("scripts/")]
    local_modules = {p.stem for _rel, p in scanned if p.suffix == ".py"}
    for _rel, p in scanned:
        if p.suffix == ".py" and p.name == "__init__.py":
            local_modules.add(p.parent.name)

    for rel, path in scanned:
        suffix = path.suffix.lower()
        if suffix == ".py":
            record: Dict[str, Any] = {"file": rel, "compile": "ok", "help": "not_run"}
            script_records.append(record)
            src = read_text_file(path)
            if src is None:
                record["compile"] = "unreadable"
                continue
            try:
                compile(src, str(path), "exec")
                tree = ast.parse(src, filename=str(path))
            except SyntaxError as exc:
                record["compile"] = "failed"
                ctx.add(
                    "PY001", rel, exc.lineno or 1,
                    message=f"Python 语法错误：{exc.msg}",
                    suggestion="按报错行号修复语法后重新体检。",
                )
                continue

            # 导入扫描
            collector = _ImportCollector()
            collector.visit(tree)
            for mod, lineno in collector.required:
                if mod in stdlib or mod in local_modules:
                    continue
                if req_present and mod.lower().replace("-", "_") in req_mods:
                    ctx.add(
                        "PORT007", rel, lineno,
                        message=f"第三方依赖 `{mod}` 已列入 requirements.txt（第 {lineno} 行导入）",
                    )
                else:
                    tail = "requirements.txt 未列出该模块" if req_present else "且未提供 requirements.txt"
                    ctx.add(
                        "PORT002", rel, lineno,
                        message=f"脚本导入非标准库模块 `{mod}`（第 {lineno} 行），{tail}",
                    )
            for mod, lineno in collector.optional:
                if mod in stdlib or mod in local_modules:
                    continue
                ctx.add(
                    "PORT003", rel, lineno,
                    message=f"可选第三方依赖 `{mod}`（try/except 导入，第 {lineno} 行）",
                )
            # 平台专属
            all_imports = collector.required + collector.optional
            seen_platform = set()
            for mod, lineno in all_imports:
                if mod in PLATFORM_MODULES and mod not in seen_platform:
                    seen_platform.add(mod)
                    ctx.add("PORT005", rel, lineno, message=f"导入平台专属模块 `{mod}`（第 {lineno} 行）")
            for idx, line in enumerate(src.splitlines(), 1):
                if PLATFORM_CALL_RE.search(line):
                    ctx.add("PORT005", rel, idx, message=f"使用 Windows 专属调用（第 {idx} 行）")
                    break
            # 反斜杠路径字面量
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    s = node.value
                    if "\\" not in s or len(s) > 200:
                        continue
                    if BACKSLASH_PATH_RE.match(s):
                        segs = [seg for seg in s.split("\\") if seg]
                        has_hint = any(seg in PATH_SEGMENT_HINT for seg in segs)
                        has_ext = any("." in seg and 1 < len(seg) <= 14 and not seg.startswith(".") for seg in segs[1:])
                        if has_hint or has_ext:
                            ctx.add(
                                "PORT004", rel, node.lineno,
                                message=f"字符串含 Windows 反斜杠路径（第 {node.lineno} 行）",
                            )
            # 编码风险
            _check_encoding_risks(ctx, rel, src, tree)

            # --help 检查
            has_argparse = any(mod == "argparse" for mod, _ in all_imports)
            has_main_guard = bool(MAIN_GUARD_RE.search(src))
            if options.run_help:
                if has_argparse and has_main_guard:
                    try:
                        proc = subprocess.run(
                            [sys.executable, "-B", str(path), "--help"],
                            cwd=str(skill_dir),
                            env=_subprocess_env(),
                            capture_output=True,
                            timeout=15,
                        )
                    except subprocess.TimeoutExpired:
                        record["help"] = "timeout"
                        ctx.add("PY002", rel, 1, message="Python 脚本 `--help` 运行超时（15s）")
                    except OSError as exc:
                        record["help"] = "error"
                        ctx.add("PY002", rel, 1, message=f"Python 脚本 `--help` 无法启动：{exc.__class__.__name__}")
                    else:
                        if proc.returncode != 0:
                            record["help"] = f"failed:{proc.returncode}"
                            err_lines = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
                            first = (err_lines[-1] if err_lines else "")[:160]
                            ctx.add(
                                "PY002", rel, 1,
                                message=f"Python 脚本 `--help` 返回非 0 退出码 {proc.returncode}：{first}",
                            )
                        else:
                            record["help"] = "ok"
                else:
                    record["help"] = "skipped"
                    if not has_argparse:
                        ctx.add("PY003", rel, 1, message="Python 脚本未发现 argparse，跳过 --help 运行检查")
                    else:
                        ctx.add("PY003", rel, 1, message="Python 脚本缺少 __main__ 守卫，跳过 --help 运行检查")

            # 无参数直跑（显式开关）
            if options.run_noargs:
                try:
                    proc = subprocess.run(
                        [sys.executable, "-B", str(path)],
                        cwd=str(skill_dir),
                        env=_subprocess_env(),
                        capture_output=True,
                        timeout=20,
                    )
                except subprocess.TimeoutExpired:
                    record["noargs"] = "timeout"
                    ctx.add("PY004", rel, 1, message="无参数直跑超时（20s）")
                except OSError as exc:
                    record["noargs"] = "error"
                    ctx.add("PY004", rel, 1, message=f"无参数直跑无法启动：{exc.__class__.__name__}")
                else:
                    record["noargs"] = str(proc.returncode)
                    ctx.add(
                        "PY004", rel, 1,
                        message=f"无参数直跑退出码 {proc.returncode}（仅记录，不代表对错）",
                        suggestion=f"若退出码非 0 且不是预期用法提示，请检查脚本参数设计；参考：{RULES['PY004'].suggestion}",
                    )
        elif suffix in SCRIPT_EXTENSIONS:
            for lineno, line in enumerate((read_text_file(path) or "").splitlines(), 1):
                if _line_has_abs_path(line):
                    ctx.add(
                        "PATH002", rel, lineno,
                        message=f"脚本含硬编码绝对路径（第 {lineno} 行），换机或上云后路径失效",
                    )
                if suffix != ".py" and WIN_REL_BACKSLASH_RE.search(line):
                    ctx.add(
                        "PORT004", rel, lineno,
                        message=f"脚本含 Windows 反斜杠路径（第 {lineno} 行）",
                    )
    # 测试提示 / 可选运行
    tests_dir = skill_dir / "tests"
    test_files: List[Path] = []
    if tests_dir.is_dir():
        for _rel, p in iter_tree(tests_dir, skip_dirs={"__pycache__", ".git"}):
            if p.suffix == ".py" and (p.name.startswith("test_") or p.name.endswith("_test.py")):
                test_files.append(p)
    if test_files:
        uses_unittest = False
        uses_pytest = False
        for p in test_files:
            t = read_text_file(p) or ""
            if "unittest" in t:
                uses_unittest = True
            if re.search(r"^\s*import\s+pytest|^\s*from\s+pytest", t, re.MULTILINE):
                uses_pytest = True
        if uses_unittest or not uses_pytest:
            cmd = "python -m unittest discover -s tests -v"
        else:
            cmd = "python -m pytest tests -q"
        ctx.add(
            "TEST001", "tests", 1,
            message=f"发现 {len(test_files)} 个测试文件；本工具默认不执行",
            suggestion=f"在 Skill 目录手动自测：{cmd}（Windows 可用 py -3 代替 python）；或体检时加 --run-tests。",
        )
        if options.run_tests:
            try:
                proc = subprocess.run(
                    [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                    cwd=str(skill_dir),
                    env=_subprocess_env(),
                    capture_output=True,
                    timeout=120,
                )
            except subprocess.TimeoutExpired:
                ctx.add("TEST002", "tests", 1, message="测试运行超时（120s）")
            except OSError as exc:
                ctx.add("TEST002", "tests", 1, message=f"测试无法启动：{exc.__class__.__name__}")
            else:
                if proc.returncode != 0:
                    tail = (proc.stderr.decode("utf-8", errors="replace").strip().splitlines() or [""])[-1][:160]
                    ctx.add("TEST002", "tests", 1, message=f"unittest discover 返回非 0（{proc.returncode}）：{tail}")
    return script_records


# ---------------------------------------------------------------------------
# 检查：密钥 / 隐私 / 绝对路径（全目录文本扫描）
# ---------------------------------------------------------------------------
SECRET_PATTERNS = [
    ("OpenAI 风格 sk- 密钥", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub 经典令牌", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained 令牌", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWS AccessKey", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack 令牌", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Bearer 令牌", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{20,}=*")),
    ("Cookie 头", re.compile(r"(?i)\b(?:set-)?cookie\s*:\s*[A-Za-z0-9_=%;.+-]{16,}")),
    ("私钥块", re.compile(r"-----BEGIN [A-Z ]{0,20}PRIVATE KEY-----")),
    (
        "疑似密钥赋值",
        re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?key|secret[_-]?key|client[_-]?secret|auth[_-]?token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-./+]{16,}['\"]"),
    ),
]
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
PLACEHOLDER_EMAIL_DOMAINS = {"example.com", "example.org", "example.net"}


def check_secrets(ctx: LintContext, skill_dir: Path) -> None:
    for rel, path in iter_scan_files(skill_dir):
        suffix = path.suffix.lower()
        if suffix not in TEXT_EXTENSIONS and path.name != "Dockerfile":
            continue
        try:
            if path.stat().st_size > MAX_SECRET_SCAN_BYTES:
                continue
        except OSError:
            continue
        text = read_text_file(path)
        if text is None:
            continue
        is_license = path.name.upper().startswith("LICENSE")
        for lineno, line in enumerate(text.splitlines(), 1):
            for pname, pat in SECRET_PATTERNS:
                if pat.search(line):
                    ctx.add(
                        "SEC001", rel, lineno,
                        message=f"疑似{pname}（第 {lineno} 行，内容已隐藏不打印）",
                    )
            if is_license:
                continue
            for m in EMAIL_RE.finditer(line):
                addr = m.group(0).lower()
                local, _sep, domain = addr.partition("@")
                if addr == "git@github.com" or local.startswith("noreply"):
                    continue
                if domain in PLACEHOLDER_EMAIL_DOMAINS:
                    continue
                ctx.add("SEC002", rel, lineno, message=f"疑似邮箱地址（第 {lineno} 行，内容已隐藏）")
                break
            low = line.lower()
            if PHONE_RE.search(line) and not any(tok in low for tok in ("doi", "http", "isbn")):
                ctx.add("SEC003", rel, lineno, message=f"疑似手机号格式（第 {lineno} 行，内容已隐藏）")


def scan_abs_paths_all(ctx: LintContext, skill_dir: Path) -> None:
    for rel, path in iter_scan_files(skill_dir):
        suffix = path.suffix.lower()
        if suffix not in TEXT_EXTENSIONS and path.name != "Dockerfile":
            continue
        if rel == "SKILL.md":
            _scan_abs_paths(ctx, "PORT001", rel, path)
        elif rel.startswith("scripts/"):
            _scan_abs_paths(ctx, "PATH002", rel, path)
        else:
            if path.name.upper().startswith("LICENSE"):
                continue
            _scan_abs_paths(ctx, "SEC004", rel, path)


# ---------------------------------------------------------------------------
# 检查：上云包体积 / 单文件 / 不应上传内容
# ---------------------------------------------------------------------------
UNSHIP_HINTS = {
    ".git": "版本库目录",
    "__pycache__": "Python 字节码缓存",
    "_scratch": "一次性草稿目录",
    "output": "本地产出/报告目录",
}


def compute_package(skill_dir: Path) -> Dict[str, Any]:
    files: List[Tuple[str, int, Path]] = []
    for rel, path in iter_tree(
        skill_dir,
        skip_dirs=PACKAGE_EXCLUDE_DIRS,
        skip_names=PACKAGE_EXCLUDE_FILES,
        skip_pyc=True,
    ):
        try:
            files.append((rel, path.stat().st_size, path))
        except OSError:
            continue
    raw = sum(size for _rel, size, _p in files)
    zip_bytes: Optional[int] = None
    if raw <= 100 * 1024 * 1024:
        buf = io.BytesIO()
        try:
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for rel, _size, path in files:
                    zf.write(path, arcname=rel)
            zip_bytes = len(buf.getvalue())
        except OSError:
            zip_bytes = None
    largest = max(files, key=lambda item: item[1]) if files else None
    return {
        "file_count": len(files),
        "raw_bytes": raw,
        "zip_bytes": zip_bytes,
        "largest": {"file": largest[0], "bytes": largest[1]} if largest else None,
        "_entries": [(rel, size) for rel, size, _p in files],
    }


def check_cloud_package(ctx: LintContext, skill_dir: Path) -> Dict[str, Any]:
    pkg = compute_package(skill_dir)
    entries = pkg.pop("_entries", [])
    zip_bytes = pkg["zip_bytes"]
    raw = pkg["raw_bytes"]
    if zip_bytes is not None:
        if zip_bytes > MAX_ZIP_BYTES:
            ctx.add(
                "CLOUD001", ".", 1,
                message=f"预计上云 ZIP 约 {zip_bytes / 1048576:.1f} MiB，超过 20 MiB 限制",
            )
    elif raw > MAX_ZIP_BYTES:
        ctx.add(
            "CLOUD001", ".", 1,
            message=f"原始体积 {raw / 1048576:.1f} MiB 已超过 20 MiB，压缩后仍可能超限",
        )
    for rel, size in entries:
        if size > LARGE_FILE_BYTES:
            ctx.add(
                "CLOUD002", rel, 1,
                message=f"单文件 {size / 1048576:.2f} MiB 超过 1 MiB 建议上限",
            )
    for bad in (".git", "_scratch", "output"):
        if (skill_dir / bad).is_dir():
            ctx.add(
                "CLOUD003", bad, 1,
                message=f"目录含不应随包上传的内容：{bad}（{UNSHIP_HINTS[bad]}）",
            )
    for cur, dirs, files in os.walk(skill_dir, followlinks=False):
        cur_path = Path(cur)
        rel_root = cur_path.relative_to(skill_dir)
        for d in list(dirs):
            if d == "__pycache__":
                rel = (rel_root / d).as_posix() if str(rel_root) != "." else d
                ctx.add(
                    "CLOUD003", rel, 1,
                    message="目录含不应随包上传的内容：__pycache__（Python 字节码缓存）",
                )
                dirs.remove(d)
        for fn in files:
            if fn.endswith((".pyc", ".pyo")):
                rel = (rel_root / fn).as_posix() if str(rel_root) != "." else fn
                ctx.add("CLOUD003", rel, 1, message="含 .pyc/.pyo 字节码文件，打包前应删除")
    return pkg


# ---------------------------------------------------------------------------
# 汇总与判定
# ---------------------------------------------------------------------------
def _skill_fails(findings: List[Dict[str, Any]], fail_on: str) -> bool:
    if fail_on == "never":
        return False
    threshold = SEVERITY_ORDER[fail_on]
    return any(SEVERITY_ORDER[f["severity"]] >= threshold for f in findings)


def lint_skill(skill_dir: Path, options: LintOptions) -> Dict[str, Any]:
    skill_dir = Path(skill_dir).resolve()
    ctx = LintContext(skill_dir)
    dir_name = skill_dir.name
    fm: Dict[str, Optional[str]] = {"name": None, "description": None, "parser": None}
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        ctx.add("FM001", "SKILL.md", 1)
    else:
        text = read_text_file(skill_md) or ""
        fm = check_frontmatter(ctx, skill_dir, text)
        check_skill_md_refs(ctx, skill_dir, text)

    script_records = check_scripts(ctx, skill_dir, options)
    check_secrets(ctx, skill_dir)
    scan_abs_paths_all(ctx, skill_dir)
    pkg = check_cloud_package(ctx, skill_dir)

    findings = sorted(ctx.findings, key=lambda f: (f.file, f.line, f.rule_id, f.message))
    finding_dicts = [f.to_dict() for f in findings]
    counts = {"error": 0, "warn": 0, "info": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    name = fm.get("name") or dir_name
    return {
        "name": name,
        "dir_name": dir_name,
        "path": str(skill_dir),
        "yaml_parser": fm.get("parser"),
        "excluded_from_package": sorted(PACKAGE_EXCLUDE_DIRS),
        "counts": counts,
        "package": pkg,
        "scripts": script_records,
        "test_prompts": build_test_prompts(name, fm.get("description") or ""),
        "findings": finding_dicts,
    }


# ---------------------------------------------------------------------------
# Markdown 渲染
# ---------------------------------------------------------------------------
def _fmt_bytes(n: Optional[int]) -> str:
    if n is None:
        return "未知"
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KiB"
    return f"{n / (1024 * 1024):.2f} MiB"


def _md_cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def render_skill_markdown(report: Dict[str, Any], fail_on: str, index: Optional[int] = None) -> str:
    name = report["dir_name"]
    verdict = "FAIL" if _skill_fails(report["findings"], fail_on) else "PASS"
    counts = report["counts"]
    pkg = report["package"]
    largest = pkg.get("largest")
    largest_txt = (
        f"`{largest['file']}`（{_fmt_bytes(largest['bytes'])}）" if largest else "无文件"
    )
    heading = f"## {index}. `{name}`" if index is not None else f"## `{name}`"
    lines: List[str] = [heading, ""]
    lines.append(f"- 路径：`{report['path']}`")
    lines.append(f"- frontmatter name：`{report['name']}`（YAML 解析器：{report.get('yaml_parser') or '-'}）")
    lines.append(f"- 判定：**{verdict}**（阈值：{fail_on}）")
    lines.append(f"- 计数：error {counts.get('error', 0)} / warn {counts.get('warn', 0)} / info {counts.get('info', 0)}")
    lines.append(
        f"- 上云包估算：{pkg['file_count']} 个文件，原始 {_fmt_bytes(pkg['raw_bytes'])}，"
        f"ZIP 估算 {_fmt_bytes(pkg['zip_bytes'])}；最大文件 {largest_txt}"
    )
    lines.append("")
    findings = report["findings"]
    lines.append(f"### 发现（{len(findings)}）")
    lines.append("")
    if not findings:
        lines.append("无发现。")
    else:
        lines.append("| 严重度 | 规则 | 位置 | 问题 | 修复建议 |")
        lines.append("|---|---|---|---|---|")
        for f in findings:
            lines.append(
                f"| {f['severity']} | {f['rule_id']} | `{_md_cell(f['file'])}:{f['line']}` | "
                f"{_md_cell(f['message'])} | {_md_cell(f['suggestion'])} |"
            )
    lines.append("")
    prompts = report["test_prompts"]
    lines.append("### 触发自测提示词（启发式生成，非模型调用）")
    lines.append("")
    for key, label in (
        ("should_trigger", "应触发"),
        ("should_not_trigger", "不应触发"),
        ("boundary", "边界"),
    ):
        lines.append(f"**{label}**")
        lines.append("")
        for p in prompts.get(key, []):
            lines.append(f"- {p}")
        lines.append("")
    scripts = report.get("scripts") or []
    if scripts:
        lines.append("### 脚本检查")
        lines.append("")
        lines.append("| 文件 | 编译 | --help |")
        lines.append("|---|---|---|")
        for s in scripts:
            lines.append(f"| `{s['file']}` | {s.get('compile', '-')} | {s.get('help', '-')} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_combined_markdown(
    reports: List[Dict[str, Any]],
    fail_on: str,
    generated_at: str,
) -> str:
    total = {"error": 0, "warn": 0, "info": 0}
    for r in reports:
        for k in total:
            total[k] += r["counts"].get(k, 0)
    global_fail = any(_skill_fails(r["findings"], fail_on) for r in reports)
    lines: List[str] = []
    lines.append("# 玻尔 Skill 体检报告（scix-skill-lint）")
    lines.append("")
    lines.append(f"- 工具：{TOOL_NAME} {TOOL_VERSION}")
    lines.append(f"- 生成时间（UTC）：{generated_at}")
    lines.append(f"- 体检对象：{len(reports)} 个目录")
    lines.append(f"- 判定：**{'FAIL' if global_fail else 'PASS'}**（退出阈值：{fail_on}）")
    lines.append(f"- 合计：error {total['error']} / warn {total['warn']} / info {total['info']}")
    lines.append("")
    lines.append("## 汇总")
    lines.append("")
    lines.append("| Skill | 判定 | error | warn | info | 文件数 | ZIP 估算 |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in reports:
        verdict = "FAIL" if _skill_fails(r["findings"], fail_on) else "PASS"
        c = r["counts"]
        lines.append(
            f"| `{r['dir_name']}` | {verdict} | {c.get('error', 0)} | {c.get('warn', 0)} | "
            f"{c.get('info', 0)} | {r['package']['file_count']} | {_fmt_bytes(r['package']['zip_bytes'])} |"
        )
    lines.append("")
    for idx, r in enumerate(reports, 1):
        lines.append(render_skill_markdown(r, fail_on, index=idx))
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="skill_lint.py",
        description="玻尔 Skill 上云前体检（离线只读启发式）：输出 Markdown/JSON 报告，有 error 返回退出码 1。",
    )
    p.add_argument("skills", nargs="+", help="1..N 个 Skill 目录路径")
    p.add_argument("--json", dest="json_path", metavar="PATH", help="把完整结构化结果写成 JSON 文件")
    p.add_argument(
        "--out-dir", metavar="DIR",
        help="把每个 Skill 的 <dir>.lint.md/.lint.json 以及 summary.md/summary.json 写入该目录",
    )
    p.add_argument(
        "--fail-on", choices=FAIL_ON_CHOICES, default="error",
        help="退出码阈值：有 >= 该严重度的问题则退出码 1（默认 error；never 恒为 0）",
    )
    p.add_argument("--no-run-help", action="store_true", help="不运行带 argparse 的 Python 脚本 --help")
    p.add_argument("--run-noargs", action="store_true", help="显式允许无参数直跑 Python 脚本（默认不执行）")
    p.add_argument("--run-tests", action="store_true", help="显式运行 tests/ 下的 unittest discover（默认只提示）")
    p.add_argument("--quiet", action="store_true", help="不向 stdout 打印完整 Markdown（仍写文件与退出码）")
    return p


def _safe_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name) or "skill"


def main(argv: Optional[List[str]] = None) -> int:
    enable_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    options = LintOptions(
        fail_on=args.fail_on,
        run_help=not args.no_run_help,
        run_noargs=args.run_noargs,
        run_tests=args.run_tests,
    )
    skill_dirs: List[Path] = []
    for raw in args.skills:
        p = Path(raw)
        if not p.is_dir():
            print(f"错误：Skill 目录不存在或不是目录：{raw}", file=sys.stderr)
            return 2
        skill_dirs.append(p.resolve())

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    reports = [lint_skill(d, options) for d in skill_dirs]
    global_fail = any(_skill_fails(r["findings"], args.fail_on) for r in reports)
    total = {"error": 0, "warn": 0, "info": 0}
    for r in reports:
        for k in total:
            total[k] += r["counts"].get(k, 0)

    combined_md = render_combined_markdown(reports, args.fail_on, generated_at)
    payload = {
        "tool": TOOL_NAME,
        "version": TOOL_VERSION,
        "generated_at": generated_at,
        "fail_on": args.fail_on,
        "summary": {
            "skills": len(reports),
            "errors": total["error"],
            "warns": total["warn"],
            "infos": total["info"],
            "verdict": "fail" if global_fail else "pass",
        },
        "skills": reports,
    }

    if args.out_dir:
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        written: List[Tuple[str, Path]] = []
        used = set()
        for r in reports:
            base = _safe_filename(r["dir_name"])
            if base in used:
                base = f"{base}-{len(used) + 1}"
            used.add(base)
            md_path = out_dir / f"{base}.lint.md"
            js_path = out_dir / f"{base}.lint.json"
            md_path.write_text(render_skill_markdown(r, args.fail_on), encoding="utf-8")
            single_payload = dict(payload)
            single_payload["summary"] = {
                "skills": 1,
                "errors": r["counts"].get("error", 0),
                "warns": r["counts"].get("warn", 0),
                "infos": r["counts"].get("info", 0),
                "verdict": "fail" if _skill_fails(r["findings"], args.fail_on) else "pass",
            }
            single_payload["skills"] = [r]
            js_path.write_text(
                json.dumps(single_payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            written.append((r["dir_name"], md_path))
        (out_dir / "summary.md").write_text(combined_md, encoding="utf-8")
        (out_dir / "summary.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        if not args.quiet:
            for dir_name, md_path in written:
                r = next(x for x in reports if x["dir_name"] == dir_name)
                verdict = "FAIL" if _skill_fails(r["findings"], args.fail_on) else "PASS"
                c = r["counts"]
                print(
                    f"[{dir_name}] {verdict} error={c.get('error', 0)} warn={c.get('warn', 0)} "
                    f"info={c.get('info', 0)} -> {md_path}"
                )
            print(f"结论：{'FAIL' if global_fail else 'PASS'}（阈值 {args.fail_on}）；报告目录：{out_dir}")
    else:
        if not args.quiet:
            print(combined_md, end="")
        else:
            print(
                f"结论：{'FAIL' if global_fail else 'PASS'}（阈值 {args.fail_on}）；"
                f"error={total['error']} warn={total['warn']} info={total['info']}"
            )

    if args.json_path:
        jp = Path(args.json_path)
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not args.out_dir:
            print(f"JSON 已写入：{jp}", file=sys.stderr)

    return 1 if global_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
