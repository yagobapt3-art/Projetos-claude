#!/usr/bin/env python3
"""Cria uma operação nova ou um projeto (oferta) dentro de uma operação, sem sobrescrever nada.

  python scripts/novo_projeto.py operacao "Nome da Operação" [--mercado BR] [--idioma pt-BR] [--modelo "página + checkout"]
  python scripts/novo_projeto.py oferta "Nome da oferta" [--operacao slug]

A operação nova nasce como cópia de operacoes/_modelo, com pastas vazias próprias:
nenhum arquivo é compartilhado com as outras operações.
"""
from __future__ import annotations

import argparse
import shutil
import sys

from agencia_comum import (MODELO, OPERACOES, ErroAgencia, falhar, pasta_operacao,
                           registrar_historico, slugificar)


def criar_operacao(args):
    slug = args.slug or slugificar(args.nome)
    destino = OPERACOES / slug
    if destino.exists():
        falhar(f"Já existe operacoes/{slug}. Nada foi alterado.")
    if not MODELO.exists():
        falhar("operacoes/_modelo não existe; não há base para criar a operação.")
    shutil.copytree(MODELO, destino)
    cfg = destino / "operacao.yaml"
    texto = cfg.read_text(encoding="utf-8")
    texto = (texto.replace("__SLUG__", slug).replace("__NOME__", args.nome)
             .replace("__MERCADO__", args.mercado).replace("__IDIOMA__", args.idioma)
             .replace("__MODELO__", args.modelo))
    cfg.write_text(texto, encoding="utf-8")
    registrar_historico(slug, f"operação criada a partir do modelo ({args.nome})")
    print(f"Operação criada: operacoes/{slug}")
    print(f"Próximo passo: python scripts/operacao.py ativar {slug} e preencher marca/, publico/ e ofertas/")


def criar_oferta(args):
    base = pasta_operacao(args.operacao)
    slug = slugificar(args.nome)
    destino = base / "ofertas" / slug
    if destino.exists():
        falhar(f"Já existe {destino.relative_to(OPERACOES)}. Nada foi alterado.")
    for sub in ("01-mineracao", "02-pesquisa", "03-engenharia-reversa", "04-oferta", "05-copy",
                "06-criativos", "07-video", "08-paginas", "09-revisao", "10-trafego"):
        (destino / sub).mkdir(parents=True)
    (destino / "resumo-oferta.md").write_text(
        f"# {args.nome}\n\nOperação: {base.name}\n\n"
        "## Promessa\n\n## Mecanismo\n\n## Preço e pilha de valor\n\n"
        "## Público (resumo; detalhe em ../../publico/publico.md)\n\n## Objeções\n\n## Status\nem pesquisa\n",
        encoding="utf-8")
    registrar_historico(base.name, f"oferta criada: {slug}")
    print(f"Oferta criada: {destino.relative_to(OPERACOES.parent)}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="tipo", required=True)
    o = sub.add_parser("operacao")
    o.add_argument("nome")
    o.add_argument("--slug")
    o.add_argument("--mercado", default="BR")
    o.add_argument("--idioma", default="pt-BR")
    o.add_argument("--modelo", default="a definir")
    o.set_defaults(f=criar_operacao)
    f = sub.add_parser("oferta")
    f.add_argument("nome")
    f.add_argument("--operacao")
    f.set_defaults(f=criar_oferta)
    args = p.parse_args()
    try:
        args.f(args)
    except ErroAgencia as e:
        falhar(str(e))


if __name__ == "__main__":
    sys.exit(main())
