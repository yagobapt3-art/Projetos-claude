#!/usr/bin/env python3
"""Laboratório de referências: recebe criativos (seus ou de concorrentes), extrai os fatos
mensuráveis e prepara a análise e as combinações. Tudo local e grátis.

  python scripts/laboratorio.py importar anuncio.mp4 print.png --origem concorrente --marca "Concorrente X" [--link URL]
  python scripts/laboratorio.py analisar <id>|todos [--sem-transcricao] [--modelo small]
  python scripts/laboratorio.py listar
  python scripts/laboratorio.py combinar <id1> <id2> [...] --nome "selfie-com-prova"

O que a análise automática mede (fatos, não opinião):
  vídeo: duração, formato, cortes (detecção de cena), duração média dos planos, cortes por minuto,
         quadros-chave, storyboard, transcrição com tempo de cada palavra, fala dos 3 primeiros
         segundos (o gancho falado), texto na tela por OCR (gancho escrito, oferta, CTA), palavras por minuto
  imagem: tamanho e proporção, texto por OCR, paleta de cores
  áudio: transcrição
O agente engenheiro-reverso (skill laboratorio-referencias) lê esses fatos e escreve a parte de
julgamento no analise.md: gancho, promessa, copy, CTA, estrutura, animações e o que modelar sem copiar.

Tudo fica em operacoes/<ativa>/referencias/ (entrada/, analises/, combinacoes/): cada operação tem
o seu laboratório.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from agencia_comum import (ErroAgencia, achar_ffmpeg, achar_tesseract, falhar, pasta_operacao,
                           registrar_historico, slugificar)

VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
IMAGEM = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
AUDIO = {".mp3", ".wav", ".m4a", ".ogg", ".opus", ".aac"}


def tipo_de(arq: Path) -> str:
    s = arq.suffix.lower()
    return "video" if s in VIDEO else "imagem" if s in IMAGEM else "audio" if s in AUDIO else "outro"


def lab(op) -> Path:
    return pasta_operacao(op) / "referencias"


# ---------- importar ----------

def cmd_importar(a):
    base = lab(a.operacao)
    ids = []
    for nome in a.arquivos:
        arq = Path(nome)
        if not arq.exists():
            raise ErroAgencia(f"Arquivo não encontrado: {arq}")
        t = tipo_de(arq)
        if t == "outro":
            raise ErroAgencia(f"Tipo não suportado: {arq.name} (vídeo, imagem ou áudio)")
        rid = f"{dt.date.today():%Y%m%d}-{slugificar(a.marca or a.origem)[:20]}-{slugificar(arq.stem)[:30]}"
        destino = base / "entrada" / rid
        n = 2
        while destino.exists():
            destino = base / "entrada" / f"{rid}-{n}"
            n += 1
        destino.mkdir(parents=True)
        shutil.copy2(arq, destino / f"original{arq.suffix.lower()}")
        meta = {"id": destino.name, "tipo": t, "origem": a.origem, "marca": a.marca or "", "link": a.link or "",
                "arquivo_original": arq.name, "importado_em": dt.datetime.now().isoformat(timespec="seconds"),
                "nota": a.nota or ""}
        (destino / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        ids.append(destino.name)
        print(f"Importado: {destino.name} ({t})")
    registrar_historico(base.parent.name, f"laboratório: importados {len(ids)} ({', '.join(ids)})")
    return ids


# ---------- medições ----------

def ffmpeg(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([achar_ffmpeg(), "-hide_banner"] + args, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def duracao_e_tamanho(video: Path) -> tuple[float, int, int]:
    r = ffmpeg(["-i", str(video)])
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    m2 = re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})", r.stderr)
    w, h = (int(m2.group(1)), int(m2.group(2))) if m2 else (0, 0)
    if re.search(r"rotate\s*:\s*-?(90|270)|rotation of -?90", r.stderr):
        w, h = h, w
    return dur, w, h


def detectar_cortes(video: Path, limiar: float) -> list[float]:
    """Detecta cortes comparando a cor (RGB) de quadros consecutivos em miniatura.

    A métrica 'scene' do FFmpeg olha quase só o brilho e perde cortes entre cenas de brilho parecido.
    Aqui: diferença média absoluta em RGB; corte quando passa de max(limiar*100, 4x a mediana).
    """
    W, H = 48, 48
    r = subprocess.run([achar_ffmpeg(), "-hide_banner", "-v", "error", "-i", str(video), "-an",
                        "-vf", f"scale={W}:{H},format=rgb24", "-f", "rawvideo", "-"], capture_output=True)
    dados, tam = r.stdout, W * H * 3
    n = len(dados) // tam
    if n < 2:
        return []
    m = re.search(r"([\d.]+) fps", ffmpeg(["-i", str(video)]).stderr)
    fps = float(m.group(1)) if m else 30.0
    try:
        import numpy as np

        q = np.frombuffer(dados[: n * tam], dtype=np.uint8).reshape(n, tam).astype(np.int16)
        difs = np.abs(np.diff(q, axis=0)).mean(axis=1).tolist()
    except ImportError:
        difs = [sum(abs(a - b) for a, b in zip(dados[i * tam:(i + 1) * tam], dados[(i + 1) * tam:(i + 2) * tam])) / tam
                for i in range(n - 1)]
    mediana = sorted(difs)[len(difs) // 2]
    corte = max(limiar * 100, 4 * mediana)
    cortes, ultimo = [], -1.0
    for i, d in enumerate(difs):
        t = (i + 1) / fps
        if d > corte and t - ultimo > 0.25:  # ignora flashes dentro de 0,25 s
            cortes.append(round(t, 2))
            ultimo = t
    return cortes


def extrair_quadro(video: Path, t: float, saida: Path) -> bool:
    r = ffmpeg(["-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=540:-2", str(saida)])
    return r.returncode == 0 and saida.exists()


def ocr(imagem: Path) -> str:
    exe = achar_tesseract()
    if not exe:
        return ""
    r = subprocess.run([exe, str(imagem), "-", "-l", "por+eng+spa" if _tem_langs(exe) else "eng", "--psm", "11"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    linhas = [l.strip() for l in r.stdout.splitlines() if len(re.sub(r"[^\wÀ-ú]", "", l)) >= 3]
    return " | ".join(linhas)


_LANGS = None


def _tem_langs(exe) -> bool:
    global _LANGS
    if _LANGS is None:
        r = subprocess.run([exe, "--list-langs"], capture_output=True, text=True, errors="replace")
        _LANGS = all(l in r.stdout for l in ("por", "eng", "spa"))
    return _LANGS


def paleta(imagem: Path, n: int = 5) -> list[str]:
    from PIL import Image

    im = Image.open(imagem).convert("RGB")
    im.thumbnail((200, 200))
    q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    contagem = sorted(q.getcolors(), reverse=True)
    return ["#%02X%02X%02X" % tuple(pal[i * 3:i * 3 + 3]) for _, i in contagem[:n]]


def storyboard(quadros: list[tuple[float, Path]], saida: Path):
    from PIL import Image, ImageDraw

    if not quadros:
        return
    ims = [(t, Image.open(p)) for t, p in quadros[:24]]
    w = 270
    h = int(ims[0][1].height * w / ims[0][1].width)
    cols = min(6, len(ims))
    linhas = (len(ims) + cols - 1) // cols
    folha = Image.new("RGB", (cols * w, linhas * (h + 28)), (20, 20, 20))
    d = ImageDraw.Draw(folha)
    for i, (t, im) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + 28)
        folha.paste(im.resize((w, h)), (x, y + 28))
        d.text((x + 6, y + 6), f"{t:.1f}s", fill=(255, 220, 0))
    folha.save(saida, quality=85)


def transcrever(arq: Path, modelo: str) -> tuple[list[dict], str]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return [], "faster-whisper não instalado"
    try:
        m = WhisperModel(modelo, device="cpu", compute_type="int8")
        segs, info = m.transcribe(str(arq), word_timestamps=True)
        pal = [{"inicio": round(w.start, 2), "fim": round(w.end, 2), "palavra": w.word.strip()}
               for s in segs for w in (s.words or [])]
        return pal, info.language
    except Exception as e:  # modelo não baixado, sem rede etc.
        return [], f"falhou: {e}"


# ---------- analisar ----------

def analisar_um(pasta_ent: Path, a) -> Path:
    meta = json.loads((pasta_ent / "meta.json").read_text(encoding="utf-8"))
    orig = next(pasta_ent.glob("original.*"))
    destino = pasta_ent.parent.parent / "analises" / meta["id"]
    (destino / "quadros").mkdir(parents=True, exist_ok=True)
    res = {"id": meta["id"], "tipo": meta["tipo"], "origem": meta["origem"], "marca": meta["marca"], "link": meta["link"]}

    if meta["tipo"] == "video":
        dur, w, h = duracao_e_tamanho(orig)
        cortes = [c for c in detectar_cortes(orig, a.limiar) if c > 0.2]
        planos = [0.0] + cortes + [dur]
        duracoes = [round(planos[i + 1] - planos[i], 2) for i in range(len(planos) - 1)]
        marcas = sorted(set([0.3, min(1.5, dur / 2), min(3.0, dur - 0.1)] + [c + 0.15 for c in cortes]))
        quadros, textos = [], []
        for t in marcas:
            if t >= dur:
                continue
            q = destino / "quadros" / f"q_{t:06.2f}.jpg"
            if extrair_quadro(orig, t, q):
                quadros.append((t, q))
                tx = ocr(q)
                if tx:
                    textos.append({"t": round(t, 2), "texto": tx})
        storyboard(quadros, destino / "storyboard.jpg")
        pal, idioma = ([], "pulada") if a.sem_transcricao else transcrever(orig, a.modelo)
        fala = " ".join(p["palavra"] for p in pal)
        res.update({
            "duracao_s": round(dur, 2), "largura": w, "altura": h,
            "proporcao": f"{w}x{h}" + (" (9:16)" if h and abs(w / h - 9 / 16) < .02 else " (4:5)" if h and abs(w / h - .8) < .02
                                       else " (1:1)" if h and abs(w / h - 1) < .02 else ""),
            "cortes_s": cortes, "n_planos": len(duracoes), "plano_medio_s": round(sum(duracoes) / len(duracoes), 2) if duracoes else None,
            "cortes_por_minuto": round(len(cortes) / dur * 60, 1) if dur else None,
            "texto_na_tela": textos,
            "texto_na_tela_3s": " | ".join(x["texto"] for x in textos if x["t"] <= 3.1),
            "idioma_fala": idioma, "transcricao": fala,
            "fala_3s": " ".join(p["palavra"] for p in pal if p["inicio"] < 3.0),
            "palavras_por_minuto": round(len(pal) / dur * 60) if dur and pal else None,
            "palavras": pal,
        })
    elif meta["tipo"] == "imagem":
        from PIL import Image

        im = Image.open(orig)
        res.update({"largura": im.width, "altura": im.height, "texto_na_tela": ocr(orig), "paleta": paleta(orig)})
        shutil.copy2(orig, destino / f"quadros/imagem{orig.suffix}")
    elif meta["tipo"] == "audio":
        pal, idioma = transcrever(orig, a.modelo)
        res.update({"idioma_fala": idioma, "transcricao": " ".join(p["palavra"] for p in pal), "palavras": pal})

    (destino / "analise.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (destino / "analise.md").write_text(relatorio_md(res), encoding="utf-8")
    return destino


def relatorio_md(r: dict) -> str:
    L = [f"# Análise {r['id']}", "", f"Origem: {r['origem']} | Marca: {r['marca'] or '-'} | Link: {r['link'] or '-'}", "",
         "## Fatos medidos (automático)", ""]
    if r["tipo"] == "video":
        L += [f"- Duração: {r['duracao_s']} s | formato {r['proporcao']}",
              f"- Planos: {r['n_planos']} | plano médio {r['plano_medio_s']} s | {r['cortes_por_minuto']} cortes/min",
              f"- Cortes em: {', '.join(str(c) for c in r['cortes_s']) or 'nenhum (plano único)'}",
              f"- Fala nos 3 primeiros segundos: \"{r['fala_3s'] or '-'}\"",
              f"- Texto na tela nos 3 primeiros segundos: \"{r['texto_na_tela_3s'] or '-'}\"",
              f"- Ritmo de fala: {r['palavras_por_minuto'] or '-'} palavras/min | idioma {r['idioma_fala']}",
              "- Storyboard: storyboard.jpg | quadros: quadros/", "", "### Transcrição", "", r["transcricao"] or "(sem fala ou transcrição pulada)",
              "", "### Texto na tela por momento", ""]
        L += [f"- {x['t']}s: {x['texto']}" for x in r["texto_na_tela"]] or ["- (nenhum texto detectado)"]
    elif r["tipo"] == "imagem":
        L += [f"- Tamanho: {r['largura']}x{r['altura']}", f"- Paleta: {', '.join(r['paleta'])}",
              f"- Texto (OCR): {r['texto_na_tela'] or '-'}"]
    else:
        L += ["### Transcrição", "", r.get("transcricao") or "-"]
    L += ["", "## Leitura do criativo (preencher pelo agente engenheiro-reverso)", "",
          "| Elemento | O que o criativo faz | Evidência (tempo ou trecho) |", "|---|---|---|",
          "| Gancho (0–3 s) | | |", "| Promessa | | |", "| Mecanismo ou prova | | |", "| Oferta e preço | | |",
          "| CTA | | |", "| Estrutura (sequência de blocos) | | |", "| Cortes e ritmo | | |",
          "| Animações, textos e efeitos | | |", "| Formato (UGC, demonstração, antes e depois…) | | |", "",
          "## Por que provavelmente funciona", "", "## O que modelar (estrutura, não texto nem imagem)", "",
          "## Riscos de política ou de cópia", ""]
    return "\n".join(L) + "\n"


def cmd_analisar(a):
    ent = lab(a.operacao) / "entrada"
    alvos = sorted(p for p in ent.iterdir() if p.is_dir()) if a.id == "todos" else [ent / a.id]
    for p in alvos:
        if not (p / "meta.json").exists():
            raise ErroAgencia(f"Referência '{p.name}' não existe nesta operação")
        d = analisar_um(p, a)
        print(f"Analisado: {p.name} → {d / 'analise.md'}")
    registrar_historico(ent.parent.parent.name, f"laboratório: analisadas {len(alvos)} referência(s)")


def cmd_listar(a):
    base = lab(a.operacao)
    n = analisadas = 0
    for p in sorted((base / "entrada").iterdir()):
        if not (p / "meta.json").exists():
            continue
        m = json.loads((p / "meta.json").read_text(encoding="utf-8"))
        feito = (base / "analises" / p.name / "analise.json").exists()
        n += 1
        analisadas += feito
        print(f"{p.name:60} {m['tipo']:7} {m['origem']:11} {m['marca'][:20]:20} {'analisada' if feito else 'pendente'}")
    combos = len(list((base / "combinacoes").glob("*.md")))
    print(f"Operação {base.parent.name}: {n} referência(s), {analisadas} analisada(s), {combos} combinação(ões)")


def cmd_combinar(a):
    base = lab(a.operacao)
    linhas = []
    for rid in a.ids:
        arq = base / "analises" / rid / "analise.json"
        if not arq.exists():
            raise ErroAgencia(f"'{rid}' ainda não foi analisada (rode: analisar {rid})")
        r = json.loads(arq.read_text(encoding="utf-8"))
        linhas.append(f"| {rid} | {r.get('origem')} | {r.get('marca') or '-'} | {r.get('duracao_s', '-')} | "
                      f"{r.get('cortes_por_minuto', '-')} | {(r.get('fala_3s') or r.get('texto_na_tela_3s') or str(r.get('texto_na_tela', ''))[:80]) or '-'} |")
    nome = slugificar(a.nome)
    destino = base / "combinacoes" / f"{nome}.md"
    if destino.exists():
        raise ErroAgencia(f"Já existe a combinação {destino.name}; escolha outro --nome")
    destino.write_text("\n".join([
        f"# Combinação: {a.nome}", "", "## Referências usadas", "",
        "| Referência | Origem | Marca | Duração (s) | Cortes/min | Gancho medido |", "|---|---|---|---|---|---|", *linhas, "",
        "## O que vem de cada referência (preencher pelo diretor-criativo)", "",
        "| Elemento | Vem de | Como adaptamos para a nossa oferta |", "|---|---|---|",
        "| Gancho | | |", "| Estrutura | | |", "| Prova | | |", "| Ritmo e cortes | | |", "| Visual e animação | | |", "| CTA | | |", "",
        "## Conceito resultante", "", "## Roteiro ou brief (vai para criativos/briefs/)", "",
        "## Checagem: não copia texto, imagem, marca ou pessoa de ninguém", "- [ ] texto original", "- [ ] imagens próprias ou geradas",
        "- [ ] sem depoimento inventado", "- [ ] passou no revisor-compliance", ""]), encoding="utf-8")
    registrar_historico(base.parent.name, f"laboratório: combinação {nome} criada com {len(a.ids)} referências")
    print(f"Combinação criada: {destino}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--operacao")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("importar", parents=[comum])
    s.add_argument("arquivos", nargs="+")
    s.add_argument("--origem", choices=["concorrente", "proprio", "inspiracao"], default="concorrente")
    s.add_argument("--marca")
    s.add_argument("--link")
    s.add_argument("--nota")
    s.set_defaults(f=cmd_importar)
    s = sub.add_parser("analisar", parents=[comum])
    s.add_argument("id")
    s.add_argument("--sem-transcricao", action="store_true")
    s.add_argument("--modelo", default="small")
    s.add_argument("--limiar", type=float, default=0.12, help="sensibilidade da detecção de corte (0.1 a 0.5; menor = mais sensível)")
    s.set_defaults(f=cmd_analisar)
    sub.add_parser("listar", parents=[comum]).set_defaults(f=cmd_listar)
    s = sub.add_parser("combinar", parents=[comum])
    s.add_argument("ids", nargs="+")
    s.add_argument("--nome", required=True)
    s.set_defaults(f=cmd_combinar)
    a = p.parse_args()
    try:
        a.f(a)
    except ErroAgencia as e:
        falhar(str(e))


if __name__ == "__main__":
    sys.exit(main())
