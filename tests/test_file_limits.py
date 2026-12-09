"""REQ-QUAL-04 (SFT-38): no source file may exceed 650 lines.

Oversized files must be split into correctly patterned modules (views packages,
template partials + static assets, per-domain modules, test modules) — never
truncated, never padded. This gate hard-fails on any py/ts/vue/html file over
the cap anywhere in the repository (excluding vendored/node_modules trees).
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAP = 650
SUFFIXES = {".py", ".ts", ".vue", ".html"}
SKIP_PARTS = {
    "node_modules",
    ".git",
    ".venv",
    "dist",
    "build",
    "migrations",
    "backups",
    "locale",
    "deploy_head",
}


def _oversized() -> list[str]:
    out = []
    for path in ROOT.rglob("*"):
        if path.suffix not in SUFFIXES or not path.is_file():
            continue
        if SKIP_PARTS & set(path.parts):
            continue
        n = len(path.read_text(encoding="utf-8").splitlines())
        if n > CAP:
            out.append(f"{path.relative_to(ROOT)}: {n} lines (cap {CAP})")
    return sorted(out)


def test_no_file_exceeds_650_lines():
    offenders = _oversized()
    assert not offenders, (
        "REQ-QUAL-04: files over 650 lines — split into correctly patterned "
        "modules (never truncate/pad):\n" + "\n".join(offenders)
    )
