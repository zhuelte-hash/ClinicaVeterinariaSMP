"""Retención, integridad, bloqueo y fallos del respaldo; todo en carpetas aisladas."""
import json
import time

import pytest

from app.tasks.backup_runner import BackupRunner, BackupSettings, exclusive_lock, file_hash, validate_capture


@pytest.fixture
def settings(tmp_path):
    source = tmp_path / "source"
    (source / "uploads").mkdir(parents=True)
    (source / "clinical_private").mkdir()
    (source / "uploads" / "photo.png").write_bytes(b"public-test")
    (source / "clinical_private" / "lab.pdf").write_bytes(b"private-test")
    return BackupSettings(tmp_path / "work", tmp_path / "state", source, "test-installation", 86400, 604800, 7, 4, 6)


def capture_fixture(directory):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "database.dump").write_bytes(b"test-dump")
    (directory / "uploads").mkdir()
    (directory / "uploads" / "manifest.json").write_bytes(b"ordinary-nested-file")
    names = ["database.dump", "uploads/manifest.json"]
    manifest = {"version": 1, "files": {name: file_hash(directory / name) for name in names}}
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return manifest


@pytest.mark.parametrize("case", ["changed", "missing", "extra", "invalid-path"])
def test_restore_rejects_tampered_capture_before_database_access(tmp_path, case):
    directory = tmp_path / "capture"
    manifest = capture_fixture(directory)
    assert validate_capture(directory) == manifest
    if case == "changed":
        (directory / "database.dump").write_bytes(b"corrupted")
    elif case == "missing":
        (directory / "database.dump").unlink()
    elif case == "extra":
        (directory / "extra.txt").write_bytes(b"unexpected")
    else:
        manifest["files"]["../outside"] = "0" * 64
        (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError):
        validate_capture(directory)


def test_capture_includes_dump_and_both_file_directories(settings, monkeypatch):
    runner = BackupRunner(settings)
    current = settings.work / "current"
    current.mkdir()
    def command(args, **kwargs):
        assert args[0] == "pg_dump"
        (current / "database.dump").write_bytes(b"native-dump-test")
        return ""
    monkeypatch.setattr(runner, "command", command)
    runner.capture(current)
    manifest = validate_capture(current)
    assert set(manifest["files"]) == {"database.dump", "uploads/photo.png", "clinical_private/lab.pdf"}


@pytest.mark.parametrize("failure", ["capture", "verify", "retention"])
def test_failed_cycle_preserves_last_success_removes_plaintext_and_does_not_prune_early(settings, monkeypatch, failure):
    runner = BackupRunner(settings)
    old = {"last_backup": 100, "snapshot": "previous"}
    runner.write_state(old)
    calls = []
    def fail(*args, **kwargs):
        raise RuntimeError("controlled failure")
    monkeypatch.setattr(runner, "capture", fail if failure == "capture" else capture_fixture)
    monkeypatch.setattr(runner, "restic", lambda *args: json.dumps({"message_type": "summary", "snapshot_id": "a" * 64}))
    monkeypatch.setattr(runner, "verify", fail if failure == "verify" else lambda *_: {})
    monkeypatch.setattr(runner, "retain", fail if failure == "retention" else lambda: calls.append("prune"))
    with pytest.raises(RuntimeError):
        runner.run_once()
    assert runner.state() == old
    assert not (settings.work / "current").exists()
    assert calls == []


def test_successful_cycle_records_backup_verification_and_cleans_plaintext(settings, monkeypatch):
    runner = BackupRunner(settings)
    calls = []
    monkeypatch.setattr(runner, "capture", capture_fixture)
    def restic(*args):
        calls.append(args)
        return json.dumps({"message_type": "summary", "snapshot_id": "a" * 64})
    monkeypatch.setattr(runner, "restic", restic)
    monkeypatch.setattr(runner, "verify", lambda snapshot: calls.append(("verify", snapshot)))
    result = runner.run_once()
    assert result["snapshot"] == "a" * 64 and result["last_verified"] > 0
    assert runner.healthy() and not (settings.work / "current").exists()
    assert ("check", "--read-data") in calls
    retention = next(call for call in calls if call[0] == "forget")
    assert retention[retention.index("--host") + 1] == "test-installation"
    assert retention[retention.index("--tag") + 1] == "clinica-smp"
    assert retention[retention.index("--keep-last") + 1] == "3"


def test_verification_refuses_operational_database_host(settings, monkeypatch):
    runner = BackupRunner(settings)
    monkeypatch.setattr(runner, "snapshots", lambda: [{"id": "a" * 64, "time": "2026-01-01"}])
    monkeypatch.setenv("PGHOST", "operational-db")
    monkeypatch.setenv("BACKUP_RESTORE_HOST", "operational-db")
    monkeypatch.setattr(runner, "command", lambda *_args, **_kwargs: pytest.fail("No debe acceder a PostgreSQL"))
    with pytest.raises(ValueError, match="diferente"):
        runner.verify()


def test_health_requires_a_completed_recent_backup(settings, monkeypatch):
    runner = BackupRunner(settings)
    assert not runner.healthy()
    runner.write_state({"last_backup": time.time() - settings.interval - settings.timeout - 1})
    assert not runner.healthy()


def test_lock_prevents_overlapping_backups_and_is_released_after_failure(tmp_path):
    path = tmp_path / "backup.lock"
    with exclusive_lock(path):
        with pytest.raises(OSError):
            with exclusive_lock(path):
                pytest.fail("Dos respaldos no deben entrar simultáneamente")
    with exclusive_lock(path):
        pass


def test_retention_configuration_rejects_zero(monkeypatch):
    monkeypatch.setenv("BACKUP_KEEP_DAILY", "0")
    with pytest.raises(ValueError):
        BackupSettings.from_env()
