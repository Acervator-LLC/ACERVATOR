"""Compare each skill under dev_harness/skills with its loaded copy under ~/.claude/skills, carriage returns folded."""

import sys
from pathlib import Path


def main() -> int:
    tracked_root = Path(sys.argv[1]) / "dev_harness" / "skills"
    loaded_root = Path.home() / ".claude" / "skills"
    names = sorted(p.name for p in tracked_root.iterdir() if (p / "SKILL.md").is_file())
    differ = []
    for name in names:
        tracked = (
            (tracked_root / name / "SKILL.md").read_bytes().replace(b"\r\n", b"\n")
        )
        loaded_path = loaded_root / name / "SKILL.md"
        loaded = (
            loaded_path.read_bytes().replace(b"\r\n", b"\n")
            if loaded_path.is_file()
            else None
        )
        if loaded != tracked:
            differ.append(name)
    print(f"pairs {len(names)}, differ {len(differ)}: {', '.join(differ) or 'none'}")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
