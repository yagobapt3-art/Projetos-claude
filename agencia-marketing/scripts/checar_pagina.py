#!/usr/bin/env python3
"""Confere uma página de vendas HTML antes de publicar ou de mandar para o Lovable.

  python scripts/checar_pagina.py operacoes/<op>/paginas/pagina.html [--pixel]
  python scripts/checar_pagina.py https://exemplo.com/pagina   (baixa e confere)

Reprova (código 1) se encontrar:
  - marcadores pendentes: [PREENCHER], [ ], TODO, XXX, lorem ipsum, {{...}}
  - link ou imagem local apontando para arquivo que não existe
  - página sem <title>, sem meta viewport (quebra no celular) ou sem <h1>
  - nenhum botão/link de compra (CTA)
  - promessa proibida no nicho de saúde ("cura", "garantido", "100% eficaz")
Avisa (não reprova): imagem sem alt, Pixel da Meta ausente (com --pixel vira reprovação).
"""
from __future__ import annotations

import argparse
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

PENDENTES = re.compile(r"\[(?:PREENCHER|preencher|INSERIR|inserir|TBD|tbd)[^\]]*\]|\[\s\]|\bTODO\b|\bXXX\b|lorem ipsum|\{\{[^}]+\}\}", re.I)
PROMESSAS = re.compile(r"\b(cura|curar|curado|100% eficaz|resultado garantido|garantimos resultado|elimina (as )?crises)\b", re.I)
CTA = re.compile(r"(compr|quero|garant|acess|checkout|pagar|assin|adquir|comece|baixar|whatsapp|wa\.me|pedido)", re.I)


class Leitor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.imgs, self.titulo, self.h1, self.viewport = [], [], False, 0, False
        self._em_titulo, self._ultimo_link, self.ctas, self.textos = False, None, 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._em_titulo = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta" and (a.get("name") or "").lower() == "viewport":
            self.viewport = True
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
            self._ultimo_link = a["href"]
            if CTA.search(a["href"]):
                self.ctas += 1
        elif tag == "button":
            self._ultimo_link = "button"
        elif tag == "img":
            self.imgs.append((a.get("src", ""), a.get("alt")))

    def handle_endtag(self, tag):
        if tag == "title":
            self._em_titulo = False
        if tag in ("a", "button"):
            self._ultimo_link = None

    def handle_data(self, data):
        if self._em_titulo and data.strip():
            self.titulo = True
        if self._ultimo_link and CTA.search(data):
            self.ctas += 1
        self.textos.append(data)


def checar(html: str, base: Path | None, exigir_pixel: bool) -> tuple[list[str], list[str]]:
    erros, avisos = [], []
    l = Leitor()
    l.feed(html)
    texto = " ".join(l.textos)
    for m in sorted(set(PENDENTES.findall(html)))[:10]:
        erros.append(f"marcador pendente: {m!r}")
    for m in sorted(set(x if isinstance(x, str) else x[0] for x in PROMESSAS.findall(texto)))[:10]:
        erros.append(f"promessa proibida/arriscada: {m!r}")
    if not l.titulo:
        erros.append("sem <title>")
    if not l.viewport:
        erros.append("sem <meta name=viewport> (fica quebrada no celular)")
    if l.h1 == 0:
        erros.append("sem <h1>")
    if l.ctas == 0:
        erros.append("nenhum botão ou link de compra encontrado")
    if base is not None:
        for ref in l.links + [s for s, _ in l.imgs]:
            if not ref or re.match(r"^(https?:|mailto:|tel:|#|data:|javascript:|//)", ref):
                continue
            alvo = (base / ref.split("#")[0].split("?")[0])
            if not alvo.exists():
                erros.append(f"arquivo inexistente: {ref}")
    sem_alt = [s for s, alt in l.imgs if not alt]
    if sem_alt:
        avisos.append(f"{len(sem_alt)} imagem(ns) sem alt")
    if "fbq(" not in html and "connect.facebook.net" not in html:
        (erros if exigir_pixel else avisos).append("Pixel da Meta não encontrado")
    return erros, avisos


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("alvo")
    p.add_argument("--pixel", action="store_true", help="exige Pixel da Meta")
    a = p.parse_args()
    for s in (sys.stdout,):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if re.match(r"^https?://", a.alvo):
        req = urllib.request.Request(a.alvo, headers={"User-Agent": "Mozilla/5.0 checar_pagina"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        base = None
    else:
        arq = Path(a.alvo)
        if not arq.exists():
            print(f"ERRO: arquivo não encontrado: {arq}")
            return 2
        html, base = arq.read_text(encoding="utf-8", errors="replace"), arq.parent
    erros, avisos = checar(html, base, a.pixel)
    for e in erros:
        print("REPROVA", e)
    for w in avisos:
        print("AVISO  ", w)
    print("APROVADA" if not erros else f"REPROVADA ({len(erros)} problema(s))")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
