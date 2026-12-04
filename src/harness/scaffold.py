"""Inicialização automática de novos projetos."""

import stat
from pathlib import Path
from typing import Literal

ENUNCIADO_TEMPLATE = """# Apaga estas linhas de exemplo e cola aqui o enunciado completo do teu projeto.
# Depois de gravares este ficheiro, corre no terminal:
#   uv run harness spec generate .
"""

POM_XML_TEMPLATE = """<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>pt.harness</groupId>
    <artifactId>{nome}</artifactId>
    <version>1.0-SNAPSHOT</version>
    <properties>
        <maven.compiler.source>17</maven.compiler.source>
        <maven.compiler.target>17</maven.compiler.target>
        <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    </properties>
    <dependencies>
        <dependency>
            <groupId>org.junit.jupiter</groupId>
            <artifactId>junit-jupiter</artifactId>
            <version>5.10.2</version>
            <scope>test</scope>
        </dependency>
    </dependencies>
    <build>
        <plugins>
            <plugin>
                <groupId>org.apache.maven.plugins</groupId>
                <artifactId>maven-surefire-plugin</artifactId>
                <version>3.2.5</version>
            </plugin>
        </plugins>
    </build>
</project>
"""

CABAL_TEMPLATE = """cabal-version:      2.4
name:               {nome}
version:            0.1.0.0
build-type:         Simple

library
    hs-source-dirs:   src
    exposed-modules:  Lib
    default-language: Haskell2010
    build-depends:    base >= 4.14

executable {nome}
    main-is:          Main.hs
    hs-source-dirs:   app
    default-language: Haskell2010
    build-depends:    base >= 4.14, {nome}

test-suite {nome}-test
    type:             exitcode-stdio-1.0
    hs-source-dirs:   test
    main-is:          Spec.hs
    default-language: Haskell2010
    build-depends:    base >= 4.14, {nome}
"""

MAIN_HS_TEMPLATE = """module Lib where

someFunc :: IO ()
someFunc = putStrLn "Olá, mundo!"
"""

APP_MAIN_HS_TEMPLATE = """module Main where

import Lib

main :: IO ()
main = someFunc
"""

TEST_SPEC_HS_TEMPLATE = """main :: IO ()
main = putStrLn "Testes executados com sucesso."
"""

SPEC_INICIAL_FALLBACK = """project: {nome}
language: {linguagem}
objectives:
- id: OBJ-01
  text: Implementar a funcionalidade principal de {nome}
constraints:
- id: CON-01
  text: Garantir tratamento adequado de entradas inválidas
  check:
    type: custom
    how: Verificado por teste automatizado marcado com CON-01
"""

HOOK_POST_COMMIT = """#!/usr/bin/env bash
# Hook local não bloqueante: recolhe evidência e pede sugestões ao agente
if command -v harness >/dev/null 2>&1; then 
    harness review --last-commit || true
fi
"""


def ensure_language_scaffold(
    destino: Path,
    linguagem: Literal["python", "java", "haskell"],
) -> None:
    """Garante que existem as pastas e ficheiros de build da linguagem escolhida."""
    nome = destino.resolve().name

    if linguagem == "python":
        (destino / "code").mkdir(exist_ok=True)
        (destino / "tests").mkdir(exist_ok=True)
        pyproject_file = destino / "pyproject.toml"
        if not pyproject_file.exists():
            pyproject_file.write_text(
                '[tool.pytest.ini_options]\npythonpath = ["code"]\n',
                encoding="utf-8",
            )
    elif linguagem == "java":
        (destino / "src" / "main" / "java").mkdir(parents=True, exist_ok=True)
        (destino / "src" / "test" / "java").mkdir(parents=True, exist_ok=True)
        pom_file = destino / "pom.xml"
        if not pom_file.exists():
            pom_file.write_text(POM_XML_TEMPLATE.format(nome=nome), encoding="utf-8")
    elif linguagem == "haskell":
        (destino / "src").mkdir(exist_ok=True)
        (destino / "app").mkdir(exist_ok=True)
        (destino / "test").mkdir(exist_ok=True)
        
        cabal_file = destino / f"{nome}.cabal"
        if not cabal_file.exists():
            cabal_file.write_text(CABAL_TEMPLATE.format(nome=nome), encoding="utf-8")
            
        lib_file = destino / "src" / "Lib.hs"
        if not lib_file.exists():
            lib_file.write_text(MAIN_HS_TEMPLATE, encoding="utf-8")
            
        app_file = destino / "app" / "Main.hs"
        if not app_file.exists():
            app_file.write_text(APP_MAIN_HS_TEMPLATE, encoding="utf-8")
            
        test_file = destino / "test" / "Spec.hs"
        if not test_file.exists():
            test_file.write_text(TEST_SPEC_HS_TEMPLATE, encoding="utf-8")


def init_project(destino: Path, linguagem: Literal["python", "java", "haskell"]) -> None:
    """Cria a estrutura base do projeto de acordo com a linguagem escolhida."""
    destino.mkdir(parents=True, exist_ok=True)
    nome = destino.resolve().name

    (destino / "spec").mkdir(exist_ok=True)
    (destino / "docs").mkdir(exist_ok=True)
    ensure_language_scaffold(destino, linguagem)

    enunciado_file = destino / "enunciado.txt"
    if not enunciado_file.exists():
        enunciado_file.write_text(ENUNCIADO_TEMPLATE, encoding="utf-8")

    spec_file = destino / "spec" / "project.yaml"
    if not spec_file.exists():
        spec_file.write_text(
            SPEC_INICIAL_FALLBACK.format(nome=nome, linguagem=linguagem),
            encoding="utf-8",
        )

    git_hooks = destino / ".git" / "hooks"
    if git_hooks.exists():
        hook_file = git_hooks / "post-commit"
        hook_file.write_text(HOOK_POST_COMMIT, encoding="utf-8")
        hook_file.chmod(hook_file.stat().st_mode | stat.S_IXUSR)