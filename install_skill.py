#!/usr/bin/env python3
"""Install the `zoomdeck` skill for Claude Code (user level: ~/.claude/skills/zoomdeck)."""
from pathlib import Path

kit = Path(__file__).resolve().parent
dest = Path.home() / ".claude" / "skills" / "zoomdeck"
dest.mkdir(parents=True, exist_ok=True)
text = (kit / "skill" / "SKILL.md").read_text(encoding="utf-8").replace("{{KIT}}", kit.as_posix())
(dest / "SKILL.md").write_text(text, encoding="utf-8")
print(f"ok: installed {dest / 'SKILL.md'} (toolkit at {kit.as_posix()})")
