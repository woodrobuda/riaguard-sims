# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Config precedence: flag, then environment, then file, then default."""

from pathlib import Path

from riaguard_sims.config import load_config, parse_command


def test_parse_command_json_and_shell():
    assert parse_command('["/usr/bin/python", "-m", "riaguard"]') == ["/usr/bin/python", "-m", "riaguard"]
    assert parse_command("python -m riaguard") == ["python", "-m", "riaguard"]


def test_file_then_env_then_flag(monkeypatch, tmp_path: Path):
    monkeypatch.chdir(tmp_path)
    config = tmp_path / "riaguard-sims.toml"
    config.write_text(
        'engine = "rust"\n[python]\ncommand = ["py-file", "-m", "riaguard"]\n'
        '[rust]\ncommand = ["rust-file"]\n',
        encoding="utf-8",
    )
    monkeypatch.delenv("RIAGUARD_SIMS_ENGINE", raising=False)
    monkeypatch.delenv("RIAGUARD_SIMS_PYTHON", raising=False)
    monkeypatch.delenv("RIAGUARD_SIMS_RUST", raising=False)
    monkeypatch.delenv("RIAGUARD_SIMS_CONFIG", raising=False)
    from_file = load_config()
    assert from_file.engine == "rust"
    assert from_file.python_command == ["py-file", "-m", "riaguard"]
    assert from_file.rust_command == ["rust-file"]

    monkeypatch.setenv("RIAGUARD_SIMS_ENGINE", "python")
    monkeypatch.setenv("RIAGUARD_SIMS_PYTHON", '["/opt/venv/bin/python", "-m", "riaguard"]')
    monkeypatch.setenv("RIAGUARD_SIMS_RUST", "/opt/riaguard")
    from_env = load_config()
    assert from_env.engine == "python"
    assert from_env.python_command[0] == "/opt/venv/bin/python"
    assert from_env.rust_command == ["/opt/riaguard"]

    from_flag = load_config(engine="rust", python_cmd="python3 -m riaguard", rust_cmd="riaguard-rust")
    assert from_flag.engine == "rust"
    assert from_flag.python_command == ["python3", "-m", "riaguard"]
    assert from_flag.rust_command == ["riaguard-rust"]


def test_defaults_when_nothing_is_set(monkeypatch, tmp_path: Path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("RIAGUARD_SIMS_ENGINE", raising=False)
    monkeypatch.delenv("RIAGUARD_SIMS_PYTHON", raising=False)
    monkeypatch.delenv("RIAGUARD_SIMS_RUST", raising=False)
    monkeypatch.delenv("RIAGUARD_SIMS_CONFIG", raising=False)
    cfg = load_config()
    assert cfg.engine == "python"
    assert cfg.python_command == ["python", "-m", "riaguard"]
    assert cfg.rust_command == ["riaguard"]
