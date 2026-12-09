"""REQ-I18N-01 (SFT-38): zero hardcoded user-visible strings — ratchet gate.

Every label/title/placeholder/hint/message lives only in centralized catalogs.
This test runs scripts/check_i18n_literals.py and fails when any file's
violation count EXCEEDS tests/i18n_literals_baseline.json, or when new files
appear with violations. The baseline only shrinks (drive it to zero) — it may
never grow.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "tests" / "i18n_literals_baseline.json"


def _counts() -> dict[str, int]:
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_i18n_literals.py"), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


def test_no_new_hardcoded_strings():
    baseline = json.loads(BASELINE.read_text())
    current = _counts()
    offenders = []
    for f, n in current.items():
        allowed = baseline.get(f, 0)
        if n > allowed:
            offenders.append(f"{f}: {n} violations (baseline {allowed})")
    assert not offenders, (
        "New hardcoded user-visible strings (REQ-I18N-01): use centralized "
        "catalogs (locale/*/django.po or src/i18n/{en,es}.json).\n" + "\n".join(offenders)
    )


def test_scanner_itself_detects_violations():
    """The gate must be non-vacuous: a hardcoded label it misses is a broken gate."""
    import tempfile

    from scripts.check_i18n_literals import scan_template

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as fh:
        fh.write("<button>Save changes</button><input placeholder='Type a name'>")
        path = Path(fh.name)
    hits = scan_template(path)
    path.unlink()
    assert any(h.startswith("text:") for h in hits), hits
    assert any(h.startswith("attr:placeholder") for h in hits), hits
