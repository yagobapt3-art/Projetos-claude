#!/usr/bin/env python3
"""Valida se agentes, skills e comandos estão num formato que o Claude Code lê.

Confere o cabeçalho YAML de cada arquivo, os campos obrigatórios, o nome igual
à pasta, o tamanho da descrição e as referências cruzadas (agente que cita uma
skill que não existe, comando que chama um agente que não existe).

Uso:  python tests/validar_estrutura.py
Sai com código 1 se houver erro.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    print("Instale o PyYAML: pip install pyyaml")
    sys.exit(2)

RAIZ = Path(__file__).resolve().parent.parent
CLAUDE = RAIZ / ".claude"
NOME_OK = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

erros: list[str] = []
avisos: list[str] = []


def ler_cabecalho(arq: Path) -> dict | None:
    texto = arq.read_text(encoding="utf-8")
    if not texto.startswith("---"):
        erros.append(f"{arq.relative_to(RAIZ)}: sem cabeçalho YAML (---)")
        return None
    partes = texto.split("---", 2)
    if len(partes) < 3:
        erros.append(f"{arq.relative_to(RAIZ)}: cabeçalho YAML não fechado")
        return None
    try:
        dados = yaml.safe_load(partes[1]) or {}
    except yaml.YAMLError as e:
        erros.append(f"{arq.relative_to(RAIZ)}: YAML inválido: {str(e).splitlines()[0]}")
        return None
    if not isinstance(dados, dict):
        erros.append(f"{arq.relative_to(RAIZ)}: cabeçalho não é um mapa chave: valor")
        return None
    if not partes[2].strip():
        erros.append(f"{arq.relative_to(RAIZ)}: corpo vazio")
    return dados


def validar_skills() -> set[str]:
    nomes = set()
    for pasta in sorted(p for p in (CLAUDE / "skills").iterdir() if p.is_dir()):
        arq = pasta / "SKILL.md"
        if not arq.exists():
            erros.append(f"skills/{pasta.name}: falta SKILL.md")
            continue
        cab = ler_cabecalho(arq)
        if cab is None:
            continue
        nome, desc = cab.get("name"), cab.get("description")
        if not nome:
            erros.append(f"skills/{pasta.name}: falta 'name'")
        elif nome != pasta.name:
            erros.append(f"skills/{pasta.name}: 'name' ({nome}) diferente da pasta")
        elif not NOME_OK.match(str(nome)):
            erros.append(f"skills/{pasta.name}: nome inválido (use minúsculas e hífen)")
        if not desc:
            erros.append(f"skills/{pasta.name}: falta 'description'")
        elif len(str(desc)) > 1024:
            avisos.append(f"skills/{pasta.name}: descrição com {len(str(desc))} caracteres (o limite recomendado é 1024)")
        nomes.add(pasta.name)
    return nomes


def validar_agentes(skills: set[str]) -> set[str]:
    nomes = set()
    for arq in sorted((CLAUDE / "agents").glob("*.md")):
        cab = ler_cabecalho(arq)
        if cab is None:
            continue
        nome = cab.get("name")
        if not nome or not cab.get("description"):
            erros.append(f"agents/{arq.name}: falta 'name' ou 'description'")
            continue
        if nome != arq.stem:
            erros.append(f"agents/{arq.name}: 'name' ({nome}) diferente do arquivo")
        nomes.add(nome)
        corpo = arq.read_text(encoding="utf-8").split("---", 2)[2]
        for ref in re.findall(r"skill `([a-z0-9-]+)`", corpo):
            if ref not in skills:
                erros.append(f"agents/{arq.name}: cita a skill '{ref}', que não existe")
    return nomes


def validar_comandos(agentes: set[str], skills: set[str]) -> set[str]:
    nomes = set()
    for arq in sorted((CLAUDE / "commands").glob("*.md")):
        cab = ler_cabecalho(arq)
        if cab is None:
            continue
        if not cab.get("description"):
            erros.append(f"commands/{arq.name}: falta 'description'")
        nomes.add(arq.stem)
        corpo = arq.read_text(encoding="utf-8").split("---", 2)[2]
        for ref in re.findall(r"agente `([a-z0-9-]+)`", corpo):
            if ref not in agentes:
                erros.append(f"commands/{arq.name}: chama o agente '{ref}', que não existe")
        for ref in re.findall(r"skill `([a-z0-9-]+)`", corpo):
            if ref not in skills:
                erros.append(f"commands/{arq.name}: cita a skill '{ref}', que não existe")
    return nomes


def main() -> int:
    skills = validar_skills()
    agentes = validar_agentes(skills)
    comandos = validar_comandos(agentes, skills)
    print(f"Skills: {len(skills)} | Agentes: {len(agentes)} | Comandos: {len(comandos)}")
    for a in avisos:
        print("AVISO", a)
    for e in erros:
        print("ERRO ", e)
    print("OK" if not erros else f"{len(erros)} erro(s)")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
