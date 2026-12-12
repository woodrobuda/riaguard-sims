# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Resolve which riaguard CLI to run, and where it is installed.

Precedence for the engine name and for each command, highest first:
the CLI flag, then the environment variable, then the config file, then
the built-in default (``python -m riaguard`` and ``riaguard`` on PATH).
"""

from __future__ import annotations

import json
import os
import shlex
import tomllib
from dataclasses import dataclass
from pathlib import Path

from riaguard_sims.client import EngineClient


def parse_command(value: str | list[str]) -> list[str]:
    if isinstance(value, list):
        if not value or not all(isinstance(part, str) and part for part in value):
            raise ValueError(f"command must be a non-empty list of strings, got {value!r}")
        return list(value)
    text = value.strip()
    if not text:
        raise ValueError("command is empty")
    if text.startswith("["):
        parsed = json.loads(text)
        return parse_command(parsed)
    return shlex.split(text)


@dataclass
class Config:
    engine: str
    python_command: list[str]
    rust_command: list[str]
    config_path: Path | None = None

    def client(self, which: str | None = None) -> EngineClient:
        name = which or self.engine
        if name == "python":
            return EngineClient("python", self.python_command)
        if name == "rust":
            return EngineClient("rust", self.rust_command)
        raise ValueError(f"engine must be 'python' or 'rust', got {name!r}")


def _from_file(path: Path | None) -> dict:
    if path is None or not path.is_file():
        return {}
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} did not contain a TOML table")
    return data


def default_config_path() -> Path | None:
    env = os.environ.get("RIAGUARD_SIMS_CONFIG")
    if env:
        return Path(env)
    local = Path("riaguard-sims.toml")
    if local.is_file():
        return local
    return None


def load_config(
    *,
    config_path: Path | None = None,
    engine: str | None = None,
    python_cmd: str | None = None,
    rust_cmd: str | None = None,
) -> Config:
    path = config_path if config_path is not None else default_config_path()
    file_data = _from_file(path)
    file_engine = file_data.get("engine", "python")
    py_file = (file_data.get("python") or {}).get("command", ["python", "-m", "riaguard"])
    rust_file = (file_data.get("rust") or {}).get("command", ["riaguard"])

    resolved_engine = str(file_engine)
    if os.environ.get("RIAGUARD_SIMS_ENGINE"):
        resolved_engine = os.environ["RIAGUARD_SIMS_ENGINE"].strip()
    if engine:
        resolved_engine = engine
    if resolved_engine not in ("python", "rust"):
        raise ValueError(f"engine must be 'python' or 'rust', got {resolved_engine!r}")

    py_cmd = parse_command(py_file)
    rust_command = parse_command(rust_file)
    if os.environ.get("RIAGUARD_SIMS_PYTHON"):
        py_cmd = parse_command(os.environ["RIAGUARD_SIMS_PYTHON"])
    if os.environ.get("RIAGUARD_SIMS_RUST"):
        rust_command = parse_command(os.environ["RIAGUARD_SIMS_RUST"])
    if python_cmd:
        py_cmd = parse_command(python_cmd)
    if rust_cmd:
        rust_command = parse_command(rust_cmd)

    return Config(resolved_engine, py_cmd, rust_command, path)
