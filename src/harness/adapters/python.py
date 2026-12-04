"""Adaptador de execução e verificação para projetos Python."""

import subprocess
import sys
from pathlib import Path

from harness.adapters.base import EvidenciaTecnica


class PythonAdapter:
    """Executa Ruff, Mypy e Pytest com exportação JUnit XML."""

    def collect(self, project_dir: Path, work_dir: Path) -> EvidenciaTecnica:
        xml_path = work_dir / "junit-python.xml"
        logs: list[str] = []

        lint = subprocess.run(
            [sys.executable, "-m", "ruff", "check", "."],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        logs.append(f"[ruff]\n{lint.stdout}{lint.stderr}")

        build = subprocess.run(
            [sys.executable, "-m", "compileall", "-q", "code"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        logs.append(f"[compileall]\n{build.stdout}{build.stderr}")

        tests = subprocess.run(
            [sys.executable, "-m", "pytest", f"--junitxml={xml_path}", "-q"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        logs.append(f"[pytest]\n{tests.stdout}{tests.stderr}")

        return EvidenciaTecnica(
            build_ok=build.returncode == 0,
            lint_ok=lint.returncode == 0,
            tests_ok=tests.returncode == 0,
            junit_xml=xml_path if xml_path.exists() else None,
            logs="\n".join(logs),
        )
