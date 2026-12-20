#!/usr/bin/env python3
"""Gerencia as operações independentes da agência.

  python scripts/operacao.py listar
  python scripts/operacao.py atual
  python scripts/operacao.py ativar lumi-studio
  python scripts/operacao.py verificar          # confere estrutura e isolamento de todas

O isolamento é garantido em três camadas:
  1. cada operação tem a própria pasta operacoes/<slug>/ (marca, público, ofertas,
     concorrentes, referências, criativos, campanhas, histórico, resultados);
  2. os scripts só escrevem na operação ativa (ou na passada em --operacao);
  3. o hook .claude/hooks/guarda_operacao.py bloqueia o Claude de editar arquivos
     de uma operação que não é a ativa.
"""
from __future__ import annotations

import argparse
import re
import sys

from agencia_comum import (ARQ_ATIVA, MODELO, OPERACOES, ErroAgencia, carregar_yaml,
                           falhar, listar_operacoes, operacao_ativa, registrar_historico)

ESTRUTURA = [
    "operacao.yaml", "historico.md", "resultados.md",
    "marca/tom-de-marca.md", "marca/identidade.yaml",
    "publico/publico.md", "concorrentes/concorrentes.md",
    "ofertas", "referencias/entrada", "referencias/analises", "referencias/combinacoes",
    "criativos", "paginas", "campanhas",
]


def cmd_listar(_):
    ativa = operacao_ativa()
    ops = listar_operacoes()
    if not ops:
        print("Nenhuma operação. Crie com: python scripts/novo_projeto.py operacao \"Nome\"")
    for slug in ops:
        cfg = carregar_yaml(OPERACOES / slug / "operacao.yaml")
        marca = "*" if slug == ativa else " "
        print(f"{marca} {slug:28} {cfg.get('nome', '')} | {cfg.get('modelo_venda', '')} | {cfg.get('mercado', '')}")


def cmd_atual(_):
    a = operacao_ativa()
    print(a or "nenhuma")
    return 0 if a else 1


def cmd_ativar(args):
    if args.slug not in listar_operacoes():
        falhar(f"Operação '{args.slug}' não existe. Existentes: {', '.join(listar_operacoes())}")
    ARQ_ATIVA.write_text(args.slug + "\n", encoding="utf-8")
    registrar_historico(args.slug, "operação ativada")
    print(f"Operação ativa: {args.slug}")


def cmd_verificar(_):
    erros, ops = [], listar_operacoes()
    if not MODELO.exists():
        erros.append("falta operacoes/_modelo (base para novas operações)")
    nomes = {}
    for slug in ops:
        base = OPERACOES / slug
        for item in ESTRUTURA:
            if not (base / item).exists():
                erros.append(f"{slug}: falta {item}")
        cfg = carregar_yaml(base / "operacao.yaml")
        if cfg.get("slug") != slug:
            erros.append(f"{slug}: operacao.yaml diz slug '{cfg.get('slug')}'")
        nome = cfg.get("nome")
        if nome in nomes:
            erros.append(f"{slug}: mesmo nome de {nomes[nome]}")
        nomes[nome] = slug
        # Vazamento: arquivo de uma operação citando a pasta de outra.
        outras = [o for o in ops if o != slug]
        for arq in base.rglob("*"):
            if arq.is_file() and arq.suffix in {".md", ".yaml", ".yml", ".json", ".txt", ".csv", ".html"}:
                texto = arq.read_text(encoding="utf-8", errors="ignore")
                for o in outras:
                    if re.search(rf"operacoes[/\\]{re.escape(o)}[/\\]", texto):
                        erros.append(f"VAZAMENTO: {arq.relative_to(OPERACOES)} aponta para operacoes/{o}/")
    print(f"Operações verificadas: {len(ops)} ({', '.join(ops)})")
    for e in erros:
        print("ERRO", e)
    print("OK: estrutura completa e sem cruzamento de dados" if not erros else f"{len(erros)} problema(s)")
    return 1 if erros else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("listar").set_defaults(f=cmd_listar)
    sub.add_parser("atual").set_defaults(f=cmd_atual)
    a = sub.add_parser("ativar")
    a.add_argument("slug")
    a.set_defaults(f=cmd_ativar)
    sub.add_parser("verificar").set_defaults(f=cmd_verificar)
    args = p.parse_args()
    try:
        sys.exit(args.f(args) or 0)
    except ErroAgencia as e:
        falhar(str(e))


if __name__ == "__main__":
    main()
