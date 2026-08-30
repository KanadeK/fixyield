"""Run FixYield's local and CI release gate."""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "repair-cafe.json"
EXPECTED_REPORTS = {"allocations.csv", "report.html", "report.json"}


def run(*command: str | Path) -> None:
    rendered = [str(part) for part in command]
    print(f"+ {shlex.join(rendered)}", flush=True)
    subprocess.run(rendered, cwd=ROOT, check=True)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def installed_command(venv: Path, name: str) -> Path:
    directory = venv / ("Scripts" if os.name == "nt" else "bin")
    suffix = ".exe" if os.name == "nt" else ""
    return directory / f"{name}{suffix}"


def inspect_archives(wheel: Path, source_archive: Path) -> None:
    with zipfile.ZipFile(wheel) as archive:
        wheel_names = set(archive.namelist())
    require("fixyield/cli.py" in wheel_names, "wheel is missing fixyield/cli.py")
    require(
        any(name.endswith(".dist-info/METADATA") for name in wheel_names),
        "wheel is missing package metadata",
    )

    with tarfile.open(source_archive) as archive:
        source_names = set(archive.getnames())
    for required in ("LICENSE", "README.md", "pyproject.toml", "src/fixyield/cli.py"):
        require(
            any(name.endswith(f"/{required}") for name in source_names),
            f"source archive is missing {required}",
        )


def main() -> int:
    run("uv", "lock", "--check")
    run("uv", "run", "--no-sync", "ruff", "format", "--check", "src", "tests", "scripts")
    run("uv", "run", "--no-sync", "ruff", "check", "src", "tests", "scripts")
    run("uv", "run", "--no-sync", "mypy", "src", "scripts")
    with TemporaryDirectory(prefix="fixyield-check-", dir=ROOT) as temporary:
        workspace = Path(temporary)
        run(
            "uv",
            "run",
            "--no-sync",
            "pytest",
            "-p",
            "no:cacheprovider",
            "--basetemp",
            workspace / "pytest",
            "--cov=fixyield",
            "--cov-report=term-missing",
            "--cov-branch",
            "--cov-fail-under=90",
        )
        run(
            "uv",
            "export",
            "--quiet",
            "--format",
            "pylock.toml",
            "--locked",
            "--no-emit-project",
            "--output-file",
            workspace / "pylock.toml",
        )
        run(
            "uv",
            "run",
            "--no-sync",
            "pip-audit",
            "--locked",
            workspace,
            "--progress-spinner",
            "off",
        )

    with TemporaryDirectory(prefix="fixyield-check-", dir=ROOT) as temporary:
        workspace = Path(temporary)
        build_directory = workspace / "dist"
        run("uv", "build", "--no-build-isolation", "--out-dir", build_directory)

        wheels = tuple(build_directory.glob("*.whl"))
        source_archives = tuple(build_directory.glob("*.tar.gz"))
        require(len(wheels) == 1, "build must produce exactly one wheel")
        require(len(source_archives) == 1, "build must produce exactly one source archive")
        wheel = wheels[0]
        source_archive = source_archives[0]
        inspect_archives(wheel, source_archive)

        venv = workspace / "clean-venv"
        run("uv", "venv", "--python", sys.executable, venv)
        python = installed_command(venv, "python")
        fixyield = installed_command(venv, "fixyield")
        run("uv", "pip", "install", "--python", python, wheel)
        run(fixyield, "version")
        run(fixyield, "validate", EXAMPLE)

        report = workspace / "report"
        run(fixyield, "plan", EXAMPLE, "--output", report)
        require(
            {path.name for path in report.iterdir()} == EXPECTED_REPORTS,
            "installed CLI did not write the three expected reports",
        )

    print("FIXYIELD_CHECK=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
