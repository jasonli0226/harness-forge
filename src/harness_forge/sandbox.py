"""bwrap sandbox: build the argv that runs an untrusted command in isolation.

Inside the sandbox:
- the host root is replaced by bwrap's own tmpfs; only `/usr /bin /lib /lib64 /etc`
  and the caller's `ro_binds` are visible, read-only, at their host paths;
- `workspace` (and any `rw_binds`) are the only writable host paths;
- `/tmp` and `HOME` (always `SANDBOX_HOME`) are fresh tmpfs mounts, so nothing
  written there persists;
- the environment is only `env` (plus the forced `HOME`); it is returned for the caller
  to pass as the process environment, never placed in argv, because argv is readable
  by every local user via `/proc/<pid>/cmdline`;
- every namespace is unshared, including the network unless `network=True`.
"""

from __future__ import annotations

import os
import shutil
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import NamedTuple

__all__ = [
    "SANDBOX_HOME", "bwrap_path", "python_runtime_binds", "sandbox_python",
    "sandbox_path_env", "SandboxCommand", "sandbox_command", "assert_safe_binds",
]

BWRAP = "bwrap"
SANDBOX_HOME = Path("/home/agent")
SYSTEM_RO_DIRS = ("/usr", "/bin", "/lib", "/lib64", "/etc")
RESOLV_CONF = Path("/etc/resolv.conf")
BASE_PATH = ("/usr/bin", "/bin")


def bwrap_path() -> str:
    """The bwrap executable; raises a clear error if it is missing (call before running)."""
    found = shutil.which(BWRAP)
    if found is None:
        raise RuntimeError("bwrap is not installed; it is required to sandbox agent and test runs")
    return found


def _venv_dir() -> Path:
    # The interpreter running hforge (the project .venv under `uv run`) has pytest
    # installed, so the sandbox reuses it rather than any host python.
    return Path(sys.prefix)


MAX_SYMLINK_HOPS = 40


def _interpreter_prefixes(venv: Path) -> list[Path]:
    """Prefix dirs along the venv python's symlink chain.

    uv venvs link `bin/python` to `.../cpython-3.12-linux-x86_64-gnu/bin/python3.12`,
    whose prefix dir is itself a symlink to `cpython-3.12.13-...`. Every hop must exist
    at its own path inside the sandbox, so each hop's prefix (`<prefix>/bin/<exe>`) is bound.
    """
    prefixes: list[Path] = []
    hop = venv / "bin" / "python"
    for _ in range(MAX_SYMLINK_HOPS):
        if not hop.is_symlink():
            break
        hop = Path(os.path.normpath(hop.parent / os.readlink(hop)))
        if not hop.is_relative_to(venv):
            prefixes.append(hop.parent.parent)
    return prefixes


def python_runtime_binds() -> list[Path]:
    """The project venv plus the uv-managed interpreter it points to (symlinks and target)."""
    venv = _venv_dir()
    base = Path(sys.base_prefix)
    candidates = [venv, *_interpreter_prefixes(venv), base, base.resolve()]
    return list(dict.fromkeys(p for p in candidates if p.exists()))


def sandbox_python() -> Path:
    return _venv_dir() / "bin" / "python"


def sandbox_path_env(*extra_dirs: Path) -> str:
    """PATH giving `python`, `python3` and `pytest` from the venv, then system dirs."""
    dirs = [str(_venv_dir() / "bin"), *(str(d) for d in extra_dirs), *BASE_PATH]
    return ":".join(dict.fromkeys(dirs))


def _system_mounts() -> list[str]:
    args: list[str] = []
    for name in SYSTEM_RO_DIRS:
        path = Path(name)
        if path.is_symlink():  # usr-merged distros: /bin -> usr/bin
            args += ["--symlink", os.readlink(path), name]
        elif path.exists():
            args += ["--ro-bind", name, name]
    return args


def _resolver_mounts() -> list[str]:
    """/etc/resolv.conf often points into /run (systemd-resolved); bind that dir too."""
    if not RESOLV_CONF.is_symlink():
        return []
    target_dir = RESOLV_CONF.resolve().parent
    if target_dir.is_relative_to("/etc") or not target_dir.is_dir():
        return []
    return ["--ro-bind", str(target_dir), str(target_dir)]


def _home_rel(rel: str) -> str:
    pure = PurePosixPath(rel)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        raise ValueError(f"home_files key must be a relative path inside HOME: {rel!r}")
    return str(SANDBOX_HOME / pure)


def _existing(path: Path, kind: str) -> str:
    path = Path(path).absolute()
    if not path.exists():
        raise FileNotFoundError(f"sandbox {kind} does not exist: {path}")
    return str(path)


class SandboxCommand(NamedTuple):
    """bwrap argv plus the complete environment to run it with (`env=` of subprocess)."""

    argv: list[str]
    env: dict[str, str]


def sandbox_command(
    inner: list[str],
    workspace: Path,
    ro_binds: Sequence[Path],
    env: Mapping[str, str],
    network: bool,
    home_files: Mapping[str, Path] | None = None,
    rw_binds: Sequence[Path] = (),
) -> SandboxCommand:
    """Return the bwrap argv and environment that run `inner` with cwd `workspace`.

    `home_files` maps a path relative to `$HOME` to a host file, bound read-only.
    `rw_binds` are extra writable host paths (e.g. the agent's session dir).
    `HOME` is always `SANDBOX_HOME`; a `HOME` in `env` is overridden.
    """
    home_mounts: list[str] = []
    for rel, src in (home_files or {}).items():
        home_mounts += ["--ro-bind", _existing(src, "home file"), _home_rel(rel)]
    ws = _existing(workspace, "workspace")

    argv = [shutil.which(BWRAP) or BWRAP, "--die-with-parent", "--new-session", "--unshare-all"]
    if network:
        argv += ["--share-net"]
    argv += _system_mounts()
    if network:
        argv += _resolver_mounts()
    argv += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    argv += ["--tmpfs", str(SANDBOX_HOME), *home_mounts]
    for path in ro_binds:
        src = _existing(path, "ro bind")
        argv += ["--ro-bind", src, src]
    for path in rw_binds:
        src = _existing(path, "rw bind")
        argv += ["--bind", src, src]
    argv += ["--bind", ws, ws, "--chdir", ws]
    argv = [*argv, "--", *inner]
    assert_safe_binds(argv)
    return SandboxCommand(argv, {**env, "HOME": str(SANDBOX_HOME)})


# Number of arguments each bwrap option emitted by sandbox_command takes.
_BWRAP_ARITY = {
    "--die-with-parent": 0, "--new-session": 0, "--unshare-all": 0, "--share-net": 0,
    "--proc": 1, "--dev": 1, "--tmpfs": 1, "--chdir": 1,
    "--symlink": 2, "--ro-bind": 2, "--bind": 2,
}
_BIND_OPTIONS = ("--ro-bind", "--bind")
SENSITIVE_HOME_PATHS = (".pi", ".pi/agent/auth.json")


def _bind_sources(argv: Sequence[str]) -> list[str]:
    sources: list[str] = []
    i = 1  # argv[0] is the bwrap executable
    while i < len(argv) and argv[i] != "--":
        opt = argv[i]
        if opt not in _BWRAP_ARITY:
            raise ValueError(f"unknown bwrap option in sandbox argv: {opt!r}")
        if opt in _BIND_OPTIONS:
            sources.append(argv[i + 1])
        i += 1 + _BWRAP_ARITY[opt]
    return sources


def _forms(path: str) -> set[Path]:
    return {Path(os.path.abspath(path)), Path(os.path.realpath(path))}


def _is_unsafe_source(src: str) -> bool:
    home_forms = _forms(str(Path.home()))
    blocked = {Path("/"), Path("/home"), *home_forms}
    sensitive = {p for h in home_forms for rel in SENSITIVE_HOME_PATHS for p in _forms(str(h / rel))}
    for form in _forms(src):
        if form in blocked or any(s == form or s.is_relative_to(form) for s in sensitive):
            return True
    return False


def assert_safe_binds(argv: Sequence[str]) -> None:
    """Raise ValueError if a bind source in a bwrap argv exposes the host home or pi auth.

    Rejected: `/`, `/home`, `Path.home()`, and any ancestor of (or equal to)
    `~/.pi` or `~/.pi/agent/auth.json`. Only bind sources (not destinations) count.
    """
    for src in _bind_sources(argv):
        if _is_unsafe_source(src):
            raise ValueError(f"unsafe sandbox bind source: {src}")
