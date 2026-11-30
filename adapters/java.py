"""Adaptador para projetos Java (Maven / JUnit Surefire)."""

import subprocess
from pathlib import Path

from harness.adapters.base import EvidenciaTecnica


class JavaAdapter:
    """Executa compilação e testes Maven produzindo relatórios JUnit XML."""

    def collect(self, project_dir: Path, work_dir: Path) -> EvidenciaTecnica:
        res = subprocess.run(
            ["mvn", "-B", "test"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        reports = list((project_dir / "target" / "surefire-reports").glob("TEST*.xml"))
        xml_path = reports[0] if reports else None
        logs = f"[mvn test]\n{res.stdout}\n{res.stderr}"
        return EvidenciaTecnica(
            build_ok="COMPILATION ERROR" not in logs,
            lint_ok=res.returncode == 0,
            tests_ok=res.returncode == 0,
            junit_xml=xml_path,
            logs=logs,
        )
