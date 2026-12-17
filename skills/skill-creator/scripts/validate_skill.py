#!/usr/bin/env python3
"""Validate a skill folder: frontmatter, naming, size, and referenced files. Exit 1 on errors."""
import re
import sys
from pathlib import Path


def parse_frontmatter(fm: str) -> dict:
    # shortcut: top-level keys, inline or block-scalar (> |) values only; use PyYAML if skills need nested maps
    meta, key, block = {}, None, []
    for line in fm.splitlines():
        m = re.match(r"^([a-z_-]+):\s*(.*)$", line)
        if m:
            if key:
                meta[key] = " ".join(block)
            key, val = m.groups()
            val = val.strip()
            if re.fullmatch(r"[>|][-+]?", val):
                block = []
            else:
                meta[key], key = val.strip("'\""), None
        elif key and line.strip():
            block.append(line.strip())
    if key:
        meta[key] = " ".join(block)
    return meta


def check(folder: Path) -> list[str]:
    errs = []
    md = folder / "SKILL.md"
    if not md.is_file():
        return [f"{folder}: missing SKILL.md"]
    text = md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return [f"{md}: missing '---' frontmatter block"]
    fm, body = m.groups()
    meta = parse_frontmatter(fm)
    name, desc = meta.get("name", "").strip(), meta.get("description", "").strip()
    if not name:
        errs.append("frontmatter: 'name' is required")
    elif not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        errs.append(f"name '{name}' must be kebab-case, <= 64 chars")
    elif name != folder.name:
        errs.append(f"name '{name}' should match folder '{folder.name}'")
    if not desc:
        errs.append("frontmatter: 'description' is required")
    else:
        if len(desc) > 1024:
            errs.append(f"description is {len(desc)} chars (max 1024)")
        if not re.search(r"\b(use when|use for|use this|trigger)", desc, re.I):
            errs.append("description should say when to use it ('Use when ...')")
    lines = body.count("\n") + 1
    if lines > 500:
        errs.append(f"body is {lines} lines; move detail into references/")
    for ref in re.findall(r"\b((?:scripts|references|assets)/[\w./-]+)", body):
        if not (folder / ref).exists():
            errs.append(f"body references missing file: {ref}")
    for sub in ("scripts", "references", "assets"):
        for f in (folder / sub).rglob("*") if (folder / sub).is_dir() else []:
            if f.is_file() and f"{sub}/{f.relative_to(folder / sub)}" not in body:
                errs.append(f"bundled file never mentioned in SKILL.md: {sub}/{f.name}")
    return errs


def _selftest() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        good = Path(d) / "demo-skill"
        good.mkdir()
        (good / "SKILL.md").write_text("---\nname: demo-skill\ndescription: Does X. Use when Y.\n---\nStep 1.\n")
        assert check(good) == [], check(good)
        (good / "SKILL.md").write_text("---\nname: demo-skill\ndescription: >\n  Does X.\n  Use when Y.\nlicense: MIT\n---\nStep 1.\n")
        assert check(good) == [], check(good)
        (good / "SKILL.md").write_text("---\nname: Bad_Name\ndescription: does stuff\n---\nsee scripts/x.py\n")
        errs = check(good)
        assert any("kebab" in e for e in errs) and any("Use when" in e for e in errs) and any("missing file" in e for e in errs), errs


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
        print("selftest ok")
        sys.exit(0)
    if not sys.argv[1:]:
        sys.exit("usage: validate_skill.py <skill-folder> [...] | --selftest")
    failed = False
    for arg in sys.argv[1:]:
        errs = check(Path(arg).resolve())
        print(f"{'FAIL' if errs else 'OK  '} {arg}")
        for e in errs:
            print(f"     - {e}")
        failed |= bool(errs)
    sys.exit(1 if failed else 0)
