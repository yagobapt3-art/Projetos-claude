#!/usr/bin/env python3
"""Monta criativos estáticos nos formatos da Meta (4:5, 1:1 e 9:16) com a identidade da operação ativa.

  # um criativo
  python scripts/criativo_estatico.py --titulo "Fotos lindas sem sair de casa" \
      --texto "Ensaio pronto em até 6h, direto no seu WhatsApp" --cta "Quero meu ensaio" \
      [--imagem fundo.jpg] [--selo "+3.000 ensaios"] [--id L01-A] [--formatos 4x5,1x1,9x16]

  # um lote: arquivo YAML/JSON com uma lista de variações (mesmas chaves dos argumentos)
  python scripts/criativo_estatico.py --lote criativos/briefs/lote-01.yaml

Saída: operacoes/<ativa>/criativos/estaticos/<id>/<id>_<formato>.png
Cores, fontes e logo: operacoes/<ativa>/marca/identidade.yaml.
O texto fica dentro da área segura (no 9:16 longe do topo e da base, onde a interface cobre).
Com --imagem, a foto é recortada para preencher o quadro sem distorcer.
Imagem gerada por IA entra aqui como --imagem; este script não chama serviço pago nenhum.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from agencia_comum import ErroAgencia, falhar, identidade_visual, pasta_operacao, registrar_historico, slugificar

FORMATOS = {"4x5": (1080, 1350), "1x1": (1080, 1080), "9x16": (1080, 1920)}
# margens seguras (fração da altura) em cima e embaixo
SEGURA = {"4x5": (0.06, 0.06), "1x1": (0.06, 0.06), "9x16": (0.14, 0.20)}
FONTES_PADRAO = [
    "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


def fonte(caminho: str | None, tamanho: int) -> ImageFont.FreeTypeFont:
    for c in ([caminho] if caminho else []) + FONTES_PADRAO:
        if c and Path(c).exists():
            return ImageFont.truetype(c, tamanho)
    return ImageFont.load_default(size=tamanho)


def quebrar(draw, texto: str, f, largura: int) -> list[str]:
    linhas = []
    for paragrafo in texto.split("\n"):
        atual = ""
        for palavra in paragrafo.split():
            teste = f"{atual} {palavra}".strip()
            if draw.textlength(teste, font=f) <= largura:
                atual = teste
            else:
                if atual:
                    linhas.append(atual)
                atual = palavra
        linhas.append(atual)
    return linhas


def ajustar(draw, texto, caminho_fonte, largura, altura_max, tam_ini, tam_min=28):
    tam = tam_ini
    while tam >= tam_min:
        f = fonte(caminho_fonte, tam)
        linhas = quebrar(draw, texto, f, largura)
        alt = len(linhas) * int(tam * 1.2)
        if alt <= altura_max:
            return f, linhas, alt
        tam -= 4
    f = fonte(caminho_fonte, tam_min)
    linhas = quebrar(draw, texto, f, largura)
    return f, linhas, len(linhas) * int(tam_min * 1.2)


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def desenhar(spec: dict, formato: str, ident: dict, base_op: Path) -> Image.Image:
    W, H = FORMATOS[formato]
    cores = {k: hex_rgb(v) for k, v in (ident.get("cores") or {}).items()}
    fundo, texto_c = cores.get("fundo", (255, 255, 255)), cores.get("texto", (26, 26, 26))
    destaque = cores.get("destaque", (228, 87, 46))
    img = Image.new("RGB", (W, H), fundo)
    margem = int(W * 0.07)
    topo_seg, base_seg = (int(H * f) for f in SEGURA[formato])

    if spec.get("imagem"):
        caminho = Path(spec["imagem"])
        if not caminho.is_absolute() and not caminho.exists():
            caminho = base_op / caminho
        if not caminho.exists():
            raise ErroAgencia(f"Imagem não encontrada: {spec['imagem']}")
        foto = ImageOps.fit(Image.open(caminho).convert("RGB"), (W, H), Image.LANCZOS)
        img.paste(foto)
        # véu escuro na metade de baixo para o texto ler sobre a foto
        veu = Image.new("L", (W, H), 0)
        dv = ImageDraw.Draw(veu)
        for y in range(H // 3, H):
            dv.line([(0, y), (W, y)], fill=int(190 * (y - H // 3) / (H - H // 3)))
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, veu.filter(ImageFilter.GaussianBlur(8)))
        texto_c = (255, 255, 255)

    d = ImageDraw.Draw(img)
    largura = W - 2 * margem
    area_util = H - topo_seg - base_seg

    # CTA (botão) ancorado na base segura
    cta_alt = 0
    if spec.get("cta"):
        fc = fonte(ident.get("fonte_titulo"), 46)
        tw = d.textlength(spec["cta"], font=fc)
        bw, bh = min(int(tw + 100), largura), 110
        bx, by = (W - bw) // 2, H - base_seg - bh
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2, fill=cores.get("cta_fundo", texto_c))
        d.text((W // 2, by + bh // 2), spec["cta"], font=fc, fill=cores.get("cta_texto", fundo), anchor="mm")
        cta_alt = bh + 40

    # título e texto
    ft, lt, at = ajustar(d, spec["titulo"], ident.get("fonte_titulo"), largura, int(area_util * 0.45), 92)
    fx, lx, ax = (None, [], 0)
    if spec.get("texto"):
        fx, lx, ax = ajustar(d, spec["texto"], ident.get("fonte_texto"), largura, int(area_util * 0.25), 48, 26)
    bloco = at + (30 + ax if lx else 0)
    y = (H - base_seg - cta_alt - bloco) if spec.get("imagem") else topo_seg + max(0, (area_util - cta_alt - bloco) // 2)
    for linha in lt:
        d.text((W // 2, y), linha, font=ft, fill=texto_c, anchor="ma")
        y += int(ft.size * 1.2)
    if lx:
        y += 30
        for linha in lx:
            d.text((W // 2, y), linha, font=fx, fill=texto_c, anchor="ma")
            y += int(fx.size * 1.2)

    # selo no canto superior, dentro da área segura
    if spec.get("selo"):
        fs = fonte(ident.get("fonte_titulo"), 38)
        sw = int(d.textlength(spec["selo"], font=fs)) + 60
        d.rounded_rectangle([margem, topo_seg, margem + sw, topo_seg + 76], radius=38, fill=destaque)
        d.text((margem + sw // 2, topo_seg + 38), spec["selo"], font=fs, fill=(255, 255, 255), anchor="mm")

    if ident.get("logo"):
        lp = base_op / ident["logo"]
        if lp.exists():
            logo = Image.open(lp).convert("RGBA")
            logo.thumbnail((int(W * 0.22), int(H * 0.08)))
            img.paste(logo, (W - margem - logo.width, topo_seg), logo)
    return img


def gerar(spec: dict, op: str | None, formatos: list[str]) -> list[Path]:
    if not spec.get("titulo"):
        raise ErroAgencia("Cada criativo precisa de 'titulo'.")
    base = pasta_operacao(op)
    ident = identidade_visual(op)
    cid = spec.get("id") or slugificar(spec["titulo"])[:30]
    pasta = base / "criativos" / "estaticos" / cid
    pasta.mkdir(parents=True, exist_ok=True)
    saidas = []
    for fmt in formatos:
        if fmt not in FORMATOS:
            raise ErroAgencia(f"Formato desconhecido: {fmt} (use {', '.join(FORMATOS)})")
        arq = pasta / f"{cid}_{fmt}.png"
        desenhar(spec, fmt, ident, base).save(arq, optimize=True)
        saidas.append(arq)
    (pasta / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    registrar_historico(base.name, f"criativo estático {cid} gerado ({', '.join(formatos)})")
    return saidas


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--titulo")
    p.add_argument("--texto")
    p.add_argument("--cta")
    p.add_argument("--imagem")
    p.add_argument("--selo")
    p.add_argument("--id")
    p.add_argument("--lote", help="YAML ou JSON com uma lista de criativos")
    p.add_argument("--formatos", default="4x5,1x1,9x16")
    p.add_argument("--operacao")
    a = p.parse_args()
    formatos = [f.strip() for f in a.formatos.split(",") if f.strip()]
    try:
        if a.lote:
            arq = Path(a.lote)
            if not arq.exists():
                arq = pasta_operacao(a.operacao) / a.lote
            texto = arq.read_text(encoding="utf-8")
            if arq.suffix == ".json":
                specs = json.loads(texto)
            else:
                import yaml
                specs = yaml.safe_load(texto)
            if isinstance(specs, dict):
                specs = specs.get("criativos", [specs])
        else:
            specs = [{k: getattr(a, k) for k in ("titulo", "texto", "cta", "imagem", "selo", "id") if getattr(a, k)}]
        total = 0
        for s in specs:
            for arq in gerar(s, a.operacao, formatos):
                print(arq)
                total += 1
        print(f"{total} arquivo(s) gerado(s)")
    except ErroAgencia as e:
        falhar(str(e))


if __name__ == "__main__":
    sys.exit(main())
