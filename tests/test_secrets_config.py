# SPDX-License-Identifier: Apache-2.0
"""Secrets-file model tests (SEC-SFT-06, SFT-09 §3).

The single source of secret material is `somafoodtracking/secrets.json`:
the settings layer must fail closed (ImproperlyConfigured) when the file or a
required key is missing — never fall back to env vars or insecure defaults —
and `scripts/init_secrets.py` must generate it standalone with mode 0600.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured

from somafoodtracking.secrets_loader import load_secrets

REPO_ROOT = Path(__file__).resolve().parent.parent
INIT_SCRIPT = REPO_ROOT / "scripts" / "init_secrets.py"

REQUIRED_KEYS = {"SECRET_KEY", "DATABASE", "REDIS_URL", "AI_API_KEY", "BRIDGE_WEBHOOK_URL"}
DATABASE_KEYS = {"HOST", "PORT", "NAME", "USER", "PASSWORD"}


def _write(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data))
    return path


def _valid() -> dict:
    return {
        "SECRET_KEY": "k" * 86,
        "DATABASE": {
            "HOST": "127.0.0.1",
            "PORT": "5432",
            "NAME": "db",
            "USER": "u",
            "PASSWORD": "p",
        },
        "REDIS_URL": "redis://:pw@localhost:6379/0",
        "AI_API_KEY": "",
        "BRIDGE_WEBHOOK_URL": "",
    }


class TestLoadSecrets:
    def test_missing_file_raises_with_path_in_message(self, tmp_path):
        with pytest.raises(ImproperlyConfigured) as exc:
            load_secrets(tmp_path / "secrets.json")
        assert "secrets.json" in str(exc.value)

    def test_valid_file_returns_all_keys(self, tmp_path):
        data = load_secrets(_write(tmp_path / "secrets.json", _valid()))
        assert set(data) == REQUIRED_KEYS
        assert set(data["DATABASE"]) == DATABASE_KEYS

    @pytest.mark.parametrize("key", sorted(REQUIRED_KEYS))
    def test_missing_top_level_key_raises_naming_the_key(self, tmp_path, key):
        payload = _valid()
        del payload[key]
        with pytest.raises(ImproperlyConfigured) as exc:
            load_secrets(_write(tmp_path / "secrets.json", payload))
        assert key in str(exc.value)

    @pytest.mark.parametrize("key", sorted(DATABASE_KEYS))
    def test_missing_database_key_raises_naming_the_key(self, tmp_path, key):
        payload = _valid()
        del payload["DATABASE"][key]
        with pytest.raises(ImproperlyConfigured) as exc:
            load_secrets(_write(tmp_path / "secrets.json", payload))
        assert key in str(exc.value)

    def test_invalid_json_raises(self, tmp_path):
        path = tmp_path / "secrets.json"
        path.write_text("{not json")
        with pytest.raises(ImproperlyConfigured):
            load_secrets(path)


class TestInitSecretsScript:
    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(INIT_SCRIPT), *args],
            check=False,
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
        )

    def test_generates_required_structure_with_mode_0600(self, tmp_path):
        target = tmp_path / "secrets.json"
        res = self._run(
            "--path",
            str(target),
            "--ai-key",
            "AIKEY123",
            "--bridge-webhook",
            "https://bridge.example/hook",
        )
        assert res.returncode == 0, res.stderr
        data = json.loads(target.read_text())
        assert set(data) == REQUIRED_KEYS
        assert set(data["DATABASE"]) == DATABASE_KEYS
        assert data["AI_API_KEY"] == "AIKEY123"
        assert data["BRIDGE_WEBHOOK_URL"] == "https://bridge.example/hook"
        assert len(data["SECRET_KEY"]) >= 64, "SECRET_KEY must be a strong random value"
        assert len(data["DATABASE"]["PASSWORD"]) >= 32
        assert (target.stat().st_mode & 0o777) == 0o600

    def test_ai_key_defaults_to_empty_string_not_a_literal(self, tmp_path):
        target = tmp_path / "secrets.json"
        res = self._run("--path", str(target))
        assert res.returncode == 0, res.stderr
        data = json.loads(target.read_text())
        assert data["AI_API_KEY"] == ""
        assert data["BRIDGE_WEBHOOK_URL"] == ""

    def test_refuses_to_overwrite_existing_file(self, tmp_path):
        target = tmp_path / "secrets.json"
        self._run("--path", str(target))
        before = target.read_text()
        res = self._run("--path", str(target))
        assert res.returncode != 0, "init_secrets must refuse to overwrite"
        assert target.read_text() == before
