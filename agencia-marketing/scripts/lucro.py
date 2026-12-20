#!/usr/bin/env python3
"""Lucro real por campanha: desconta o imposto sobre o gasto com anúncios (13,85% no Brasil),
a taxa da plataforma e o custo de entrega. Também calcula o CPA de equilíbrio.

  # contas soltas
  python scripts/lucro.py conta --gasto 420 --vendas 18 --ticket 34.90
  # CPA de equilíbrio de um ticket
  python scripts/lucro.py equilibrio --ticket 27
  # planilha exportada do Gerenciador (ou CSV próprio); salva a análise na operação ativa
  python scripts/lucro.py csv campanhas.csv [--ticket 34.90] [--salvar]

Taxas e custos vêm de operacoes/<ativa>/operacao.yaml (imposto_meta, taxa_plataforma, custo_unitario)
e podem ser trocados por --imposto, --taxa e --custo.

Colunas reconhecidas no CSV (português ou inglês do Gerenciador):
  campanha: "Nome da campanha", "Campaign name", "campanha"
  gasto:    "Valor usado (BRL)", "Amount spent (BRL)", "gasto"
  vendas:   "Resultados", "Compras", "Purchases", "vendas"
  receita:  "Valor de conversão da compra", "Purchases conversion value", "receita"  (opcional)
Se não houver receita, usa vendas × --ticket. Venda real vinda do ZapData/Zuptos vale mais que a do Pixel:
quando tiver, use a coluna "vendas_reais"/"receita_real".
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

from agencia_comum import ErroAgencia, config_operacao, falhar, operacao_ativa, pasta_operacao, registrar_historico

ALIASES = {
    "campanha": ["nome da campanha", "campaign name", "campanha", "nome do anúncio", "ad name"],
    "gasto": ["valor usado (brl)", "amount spent (brl)", "valor usado", "amount spent", "gasto", "investimento"],
    "vendas": ["vendas_reais", "compras", "purchases", "resultados", "results", "vendas"],
    "receita": ["receita_real", "valor de conversão da compra", "purchases conversion value", "receita", "faturamento"],
}


def num(v) -> float:
    if v is None:
        return 0.0
    s = str(v).strip().replace("R$", "").replace(" ", "")
    if not s or s in {"-", "—"}:
        return 0.0
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def brl(v: float) -> str:
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'-' if v < 0 else ''}R$ {s}"


def taxas(args) -> tuple[float, float, float]:
    cfg = {}
    try:
        cfg = config_operacao(getattr(args, "operacao", None))
    except ErroAgencia:
        pass
    imp = args.imposto if args.imposto is not None else float(cfg.get("imposto_meta", 0.1385))
    taxa = args.taxa if args.taxa is not None else float(cfg.get("taxa_plataforma", 0.0))
    custo = args.custo if args.custo is not None else float(cfg.get("custo_unitario", 0.0))
    return imp, taxa, custo


def calcular(gasto, vendas, receita, imp, taxa, custo) -> dict:
    gasto_total = gasto * (1 + imp)
    liquido = receita * (1 - taxa) - vendas * custo
    lucro = liquido - gasto_total
    ticket = receita / vendas if vendas else 0.0
    margem_venda = ticket * (1 - taxa) - custo
    cpa_eq = margem_venda / (1 + imp) if margem_venda > 0 else 0.0
    return {
        "gasto": gasto, "imposto": gasto * imp, "gasto_total": gasto_total, "vendas": vendas,
        "receita": receita, "lucro": lucro, "cpa": gasto / vendas if vendas else None,
        "cpa_equilibrio": cpa_eq, "roas": receita / gasto if gasto else None,
        "roas_equilibrio": (1 + imp) * ticket / margem_venda if margem_venda > 0 else None,
        "zona": "verde" if lucro > 0 and vendas and gasto / vendas <= cpa_eq * 0.8 else
                "amarela" if lucro > 0 else "vermelha",
    }


def cmd_conta(args):
    imp, taxa, custo = taxas(args)
    receita = args.receita if args.receita is not None else args.vendas * args.ticket
    r = calcular(args.gasto, args.vendas, receita, imp, taxa, custo)
    print(f"Gasto {brl(r['gasto'])} + imposto {imp:.2%} ({brl(r['imposto'])}) = {brl(r['gasto_total'])}")
    print(f"Receita {brl(r['receita'])} | taxa {taxa:.2%} | custo por venda {brl(custo)}")
    print(f"Vendas {r['vendas']:.0f} | CPA {brl(r['cpa']) if r['cpa'] is not None else '-'} | "
          f"CPA de equilíbrio {brl(r['cpa_equilibrio'])}")
    roas = f"{r['roas']:.2f}" if r['roas'] else "-"
    roas_eq = f"{r['roas_equilibrio']:.2f}" if r['roas_equilibrio'] else "-"
    print(f"ROAS {roas} | ROAS de equilíbrio {roas_eq}")
    print(f"LUCRO {brl(r['lucro'])} | zona {r['zona']}")


def cmd_equilibrio(args):
    imp, taxa, custo = taxas(args)
    margem = args.ticket * (1 - taxa) - custo
    if margem <= 0:
        falhar("O ticket não cobre taxa e custo: nenhum CPA dá lucro.")
    print(f"Ticket {brl(args.ticket)} → CPA de equilíbrio {brl(margem / (1 + imp))} "
          f"(imposto {imp:.2%}, taxa {taxa:.2%}, custo {brl(custo)})")


def achar(cabecalho: list[str], chave: str) -> str | None:
    baixo = {c.strip().lower(): c for c in cabecalho}
    for a in ALIASES[chave]:
        if a in baixo:
            return baixo[a]
    return None


def cmd_csv(args):
    imp, taxa, custo = taxas(args)
    arq = Path(args.arquivo)
    if not arq.exists():
        falhar(f"Arquivo não encontrado: {arq}")
    texto = arq.read_text(encoding="utf-8-sig", errors="replace")
    sep = ";" if texto.count(";") > texto.count(",") else ","
    linhas = list(csv.DictReader(texto.splitlines(), delimiter=sep))
    if not linhas:
        falhar("CSV vazio.")
    cab = list(linhas[0].keys())
    col = {k: achar(cab, k) for k in ALIASES}
    for obrig in ("campanha", "gasto", "vendas"):
        if not col[obrig]:
            falhar(f"Não achei a coluna de '{obrig}'. Colunas do arquivo: {', '.join(cab)}")
    if not col["receita"] and not args.ticket:
        falhar("O CSV não tem receita: informe --ticket.")
    res = []
    for l in linhas:
        nome = (l.get(col["campanha"]) or "").strip()
        if not nome or nome.lower().startswith(("total", "resultados de")):
            continue
        g, v = num(l.get(col["gasto"])), num(l.get(col["vendas"]))
        rec = num(l.get(col["receita"])) if col["receita"] else v * args.ticket
        res.append((nome, calcular(g, v, rec, imp, taxa, custo)))
    res.sort(key=lambda x: x[1]["lucro"], reverse=True)
    linhas_md = ["| Campanha | Gasto c/ imposto | Vendas | CPA | CPA equilíbrio | Lucro | Zona |", "|---|---|---|---|---|---|---|"]
    for nome, r in res:
        linhas_md.append(f"| {nome} | {brl(r['gasto_total'])} | {r['vendas']:.0f} | "
                         f"{brl(r['cpa']) if r['cpa'] is not None else '-'} | {brl(r['cpa_equilibrio'])} | {brl(r['lucro'])} | {r['zona']} |")
    tot_g = sum(r["gasto_total"] for _, r in res)
    tot_l = sum(r["lucro"] for _, r in res)
    linhas_md.append(f"| **Total** | {brl(tot_g)} | {sum(r['vendas'] for _, r in res):.0f} | | | **{brl(tot_l)}** | |")
    saida = "\n".join(linhas_md)
    print(saida)
    print(f"\nPremissas: imposto {imp:.2%} sobre o gasto, taxa {taxa:.2%}, custo por venda {brl(custo)}.")
    if args.salvar:
        base = pasta_operacao(args.operacao)
        destino = base / "campanhas" / "analises" / f"lucro-{dt.date.today():%Y-%m-%d}.md"
        destino.write_text(f"# Lucro por campanha — {dt.date.today():%d/%m/%Y}\n\nFonte: {arq.name}\n\n{saida}\n", encoding="utf-8")
        registrar_historico(base.name, f"análise de lucro salva em {destino.name}")
        print(f"Salvo em {destino}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--imposto", type=float)
    comum.add_argument("--taxa", type=float)
    comum.add_argument("--custo", type=float)
    comum.add_argument("--operacao")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("conta", parents=[comum])
    c.add_argument("--gasto", type=float, required=True)
    c.add_argument("--vendas", type=float, required=True)
    c.add_argument("--ticket", type=float, default=0.0)
    c.add_argument("--receita", type=float)
    c.set_defaults(f=cmd_conta)
    e = sub.add_parser("equilibrio", parents=[comum])
    e.add_argument("--ticket", type=float, required=True)
    e.set_defaults(f=cmd_equilibrio)
    v = sub.add_parser("csv", parents=[comum])
    v.add_argument("arquivo")
    v.add_argument("--ticket", type=float)
    v.add_argument("--salvar", action="store_true")
    v.set_defaults(f=cmd_csv)
    args = p.parse_args()
    try:
        args.f(args)
    except ErroAgencia as ex:
        falhar(str(ex))


if __name__ == "__main__":
    sys.exit(main())
