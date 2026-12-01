"""Adaptador para projetos Haskell (Cabal / Hspec / Tasty)."""

import subprocess
from pathlib import Path

from harness.adapters.base import EvidenciaTecnica


class HaskellAdapter:
    """Executa build e suite de testes Haskell com exportação XML."""

    def collect(self, project_dir: Path, work_dir: Path) -> EvidenciaTecnica:
        xml_path = work_dir / "junit-haskell.xml"
        build = subprocess.run(
            ["cabal", "build"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        tests = subprocess.run(
            ["cabal", "test", f"--test-option=--xml={xml_path}"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        logs = f"[cabal build]\n{build.stderr}\n[cabal test]\n{tests.stdout} {tests.stderr}"
        return EvidenciaTecnica(
            build_ok=build.returncode == 0,
            lint_ok=build.returncode == 0,
            tests_ok=tests.returncode == 0,
            junit_xml=xml_path if xml_path.exists() else None,
            logs=logs,
        )
