#!/usr/bin/env python3
"""Teste de ponta a ponta da infraestrutura (sem gastar nada e sem criar anúncio real).

  python tests/testar_tudo.py [--rapido]     # --rapido pula transcrição (Whisper)

1. Valida o formato de agentes, skills e comandos.
2. Cria a operação temporária 'teste-automatico' e roda nela todos os scripts:
   laboratório (importar/analisar/combinar com vídeo, imagem e áudio gerados aqui), vídeo (info, hdr-sdr,
   transcrever, legendar, formatos, montar, exportar, checar), estáticos, lucro, página, novo projeto.
3. Confere que Lumi Studio e Biblioteca Neurovisual não foram tocadas (hash de todos os arquivos antes e depois).
4. Testa o hook que bloqueia gravação em operação que não é a ativa.
5. Apaga só a operação de teste e restaura a operação ativa anterior.
Precisa de: FFmpeg, Python com requirements.txt; opcional: Tesseract, eSpeak NG (fala do vídeo de teste).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PY = sys.executable
OP = "teste-automatico"
RAPIDO = "--rapido" in sys.argv
resultados: list[tuple[str, bool, str]] = []


def rodar(args, ok_codes=(0,), cwd=RAIZ, entrada=None, env=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       input=entrada, env=env)
    return r.returncode in ok_codes, r


def teste(nome, cond, detalhe=""):
    resultados.append((nome, bool(cond), detalhe))
    print(f"[{'OK' if cond else 'FALHOU'}] {nome}" + (f" — {detalhe}" if detalhe else ""), flush=True)


def py(script, *a, ok=(0,)):
    return rodar([PY, f"scripts/{script}", *a], ok_codes=ok)


def assinatura(pasta: Path) -> dict:
    return {str(p.relative_to(pasta)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(pasta.rglob("*")) if p.is_file()}


def gerar_midias(tmp: Path) -> dict:
    ff = shutil.which("ffmpeg")
    sys.path.insert(0, str(RAIZ / "scripts"))
    from agencia_comum import achar_ffmpeg
    ff = ff or achar_ffmpeg()
    fala = tmp / "fala.wav"
    texto = ("Você ainda tira fotos escondida? Agora você tem um ensaio lindo sem sair de casa. "
             "Clique no botão e chame no WhatsApp.")
    if shutil.which("espeak-ng"):
        subprocess.run(["espeak-ng", "-v", "pt-br", "-s", "150", "-w", str(fala), texto], check=True)
    elif os.name == "nt":  # voz do próprio Windows (SAPI), de preferência em português
        ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'pt*' } | Select-Object -First 1; "
              "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
              f"$s.SetOutputToWaveFile('{fala}'); $s.Speak('{texto}'); $s.Dispose()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True)
    else:
        subprocess.run([ff, "-y", "-f", "lavfi", "-i", "sine=f=440:d=9", str(fala)], check=True, capture_output=True)
    # três cenas de cores diferentes (cortes nítidos) com texto grande na tela
    fonte = next((f for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
                              "/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if Path(f).exists()), None)
    partes = []
    if fonte:  # copia a fonte para a pasta temporária: caminho sem "C:" evita o escape de ":" nos filtros do FFmpeg
        shutil.copy(fonte, tmp / "fonte.ttf")
    for i, (cor, txt) in enumerate([("0x1E3A8A", "ENSAIO EM CASA"), ("0xB91C1C", "PRONTO EM 6H"), ("0x15803D", "CHAME NO WHATS")]):
        out = tmp / f"p{i}.mp4"
        dt = f",drawtext=fontfile=fonte.ttf:text='{txt}':fontsize=110:fontcolor=white:x=(w-tw)/2:y=(h-th)/2" if fonte else ""
        r = subprocess.run([ff, "-y", "-f", "lavfi", "-i", f"color=c={cor}:s=1080x1920:d=3:r=30", "-vf", f"format=yuv420p{dt}",
                            "-c:v", "libx264", "-preset", "ultrafast", out.name], cwd=tmp, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise SystemExit("FFmpeg falhou ao gerar a mídia de teste:\n" + r.stderr[-1500:])
        partes.append(out)
    lista = tmp / "l.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes))
    mudo = tmp / "mudo.mp4"
    subprocess.run([ff, "-y", "-f", "concat", "-safe", "0", "-i", lista.name, "-c", "copy", mudo.name], cwd=tmp, check=True, capture_output=True)
    video = tmp / "anuncio_teste.mp4"
    subprocess.run([ff, "-y", "-i", str(mudo), "-i", str(fala), "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-t", "9",
                    str(video)], check=True, capture_output=True)
    # vídeo marcado como HDR (PQ) para o teste de conversão
    hdr = tmp / "iphone_hdr.mov"
    subprocess.run([ff, "-y", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:d=2:r=30", "-c:v", "libx264", "-pix_fmt", "yuv420p10le",
                    "-color_primaries", "bt2020", "-color_trc", "smpte2084", "-colorspace", "bt2020nc", str(hdr)],
                   check=True, capture_output=True)
    # imagem estilo print de anúncio
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1080, 1350), (250, 240, 230))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(fonte, 90) if fonte else ImageFont.load_default()
    d.text((80, 500), "FOTOS LINDAS", font=f, fill=(60, 40, 40))
    d.text((80, 640), "SEM ESTUDIO", font=f, fill=(200, 150, 30))
    imagem = tmp / "print_anuncio.png"
    im.save(imagem)
    return {"video": video, "hdr": hdr, "imagem": imagem, "audio": fala}


def main():
    t0 = time.time()
    ok, r = rodar([PY, "tests/validar_estrutura.py"])
    teste("Estrutura de agentes, skills e comandos", ok, r.stdout.strip().splitlines()[0] if r.stdout else r.stderr[-200:])

    ops_dir = RAIZ / "operacoes"
    ativa_antes = (RAIZ / ".operacao-ativa").read_text().strip() if (RAIZ / ".operacao-ativa").exists() else None
    protegidas = {p.name: assinatura(p) for p in ops_dir.iterdir() if p.is_dir() and not p.name.startswith("_") and p.name != OP}
    if (ops_dir / OP).exists():
        shutil.rmtree(ops_dir / OP)

    try:
        ok, r = py("novo_projeto.py", "operacao", "Teste Automático", "--slug", OP, "--mercado", "BR")
        teste("Criar operação nova a partir do modelo", ok and (ops_dir / OP / "operacao.yaml").exists(), r.stdout.strip()[:80])
        ok, r = py("novo_projeto.py", "operacao", "Teste Automático", "--slug", OP, ok=(1,))
        teste("Não sobrescreve operação existente", ok and "Nada foi alterado" in r.stderr)
        ok, r = py("operacao.py", "ativar", OP)
        teste("Ativar operação", ok)
        cfg = (ops_dir / OP / "operacao.yaml").read_text(encoding="utf-8")
        teste("Operação nova nasce sem dados das outras", all(n.split("-")[0] not in cfg.lower() for n in protegidas))
        ok, r = py("novo_projeto.py", "oferta", "Oferta de Teste")
        teste("Criar oferta dentro da operação", ok and (ops_dir / OP / "ofertas" / "oferta-de-teste" / "05-copy").exists())

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            m = gerar_midias(tmp)

            # ---------- laboratório ----------
            ok, r = py("laboratorio.py", "importar", str(m["video"]), str(m["imagem"]), "--origem", "concorrente", "--marca", "Concorrente X")
            teste("Laboratório: importar vídeo e imagem", ok, r.stderr[-200:] if not ok else "")
            ok, r = py("laboratorio.py", "importar", str(m["audio"]), "--origem", "proprio", "--marca", "Audio")
            ids = sorted(p.name for p in (ops_dir / OP / "referencias" / "entrada").iterdir() if p.is_dir())
            teste("Laboratório: importar áudio", ok and len(ids) == 3, ", ".join(ids))
            args = ["laboratorio.py", "analisar", "todos"] + (["--sem-transcricao"] if RAPIDO else [])
            ok, r = py(*args)
            teste("Laboratório: analisar tudo", ok, (r.stderr or r.stdout)[-300:] if not ok else "")
            vid = next(i for i in ids if "anuncio" in i)
            img = next(i for i in ids if "print" in i)
            a = json.loads((ops_dir / OP / "referencias" / "analises" / vid / "analise.json").read_text(encoding="utf-8"))
            teste("Laboratório: detectou os 2 cortes (3 cenas)", len(a["cortes_s"]) == 2, f"cortes={a['cortes_s']}")
            teste("Laboratório: storyboard e quadros", (ops_dir / OP / "referencias" / "analises" / vid / "storyboard.jpg").exists(),
                  f"{len(list((ops_dir / OP / 'referencias' / 'analises' / vid / 'quadros').glob('*.jpg')))} quadros")
            ocr_txt = json.dumps(a["texto_na_tela"], ensure_ascii=False).upper()
            if shutil.which("tesseract") or os.name == "nt":
                teste("Laboratório: OCR leu o texto da tela", "ENSAIO" in ocr_txt or "WHATS" in ocr_txt, ocr_txt[:120])
            if not RAPIDO:
                aud = next(i for i in ids if "audio" in i)
                a_aud = json.loads((ops_dir / OP / "referencias" / "analises" / aud / "analise.json").read_text(encoding="utf-8"))
                chave = ("ensaio", "casa", "fotos", "whatsapp")
                tr = (a.get("transcricao") or "").lower()
                tr_aud = (a_aud.get("transcricao") or "").lower()
                teste("Laboratório: transcreveu a fala do vídeo", len(tr.split()) >= 5,
                      f"\"{tr[:90]}\" | idioma {a.get('idioma_fala')} | gancho 3s: \"{a.get('fala_3s', '')}\"")
                teste("Laboratório: transcreveu o áudio", any(w in tr_aud for w in chave),
                      f"\"{tr_aud[:90]}\" | idioma {a_aud.get('idioma_fala')}")
            b = json.loads((ops_dir / OP / "referencias" / "analises" / img / "analise.json").read_text(encoding="utf-8"))
            teste("Laboratório: imagem com paleta e OCR", len(b["paleta"]) >= 2 and ("FOTOS" in b["texto_na_tela"].upper() or not shutil.which("tesseract")),
                  f"paleta={b['paleta'][:3]} ocr={b['texto_na_tela'][:40]}")
            ok, r = py("laboratorio.py", "combinar", vid, img, "--nome", "combo teste")
            teste("Laboratório: combinar referências", ok and (ops_dir / OP / "referencias" / "combinacoes" / "combo-teste.md").exists())

            # ---------- vídeo ----------
            ok, r = py("video_pipeline.py", "info", str(m["video"]))
            teste("Vídeo: info", ok and '"duracao"' in r.stdout, "" if ok else r.stderr.strip()[-300:])
            ok, r = py("video_pipeline.py", "hdr-sdr", str(m["hdr"]))
            sdr = ops_dir / OP / "criativos" / "videos" / "iphone_hdr_sdr.mp4"
            info = json.loads(py("video_pipeline.py", "info", str(sdr))[1].stdout) if sdr.exists() else {}
            teste("Vídeo: HDR do iPhone → SDR", ok and info.get("hdr") is False and info.get("pix_fmt") == "yuv420p",
                  f"transferência={info.get('color_transfer')}")
            if not RAPIDO:
                ok, r = py("video_pipeline.py", "legendar", str(m["video"]))
                leg = ops_dir / OP / "criativos" / "videos" / "anuncio_teste_legendado.mp4"
                ok_i, r_i = py("video_pipeline.py", "info", str(m["video"]))
                if not ok_i:
                    raise SystemExit("video_pipeline.py info falhou:\n" + r_i.stderr[-800:])
                dur_o = json.loads(r_i.stdout)["duracao"]
                dur_l = json.loads(py("video_pipeline.py", "info", str(leg))[1].stdout)["duracao"] if leg.exists() else 0
                teste("Vídeo: legenda queimada sem cortar duração", ok and abs(dur_o - dur_l) < 0.15, f"{dur_o:.2f}s → {dur_l:.2f}s")
            ok, r = py("video_pipeline.py", "formatos", str(m["video"]), "--formatos", "4x5,1x1")
            saidas = [ops_dir / OP / "criativos" / "videos" / f"anuncio_teste_{f}.mp4" for f in ("4x5", "1x1")]
            dims = [json.loads(py("video_pipeline.py", "info", str(s))[1].stdout) for s in saidas if s.exists()]
            teste("Vídeo: formatos 4:5 e 1:1 com fundo desfocado", ok and [(d["largura"], d["altura"]) for d in dims] == [(1080, 1350), (1080, 1080)],
                  ", ".join(f"{d['largura']}x{d['altura']} {d['duracao']:.1f}s" for d in dims))
            ok, r = py("video_pipeline.py", "exportar", str(m["video"]))
            exp = ops_dir / OP / "criativos" / "videos" / "anuncio_teste_meta.mp4"
            ok2, r2 = py("video_pipeline.py", "checar", str(exp))
            teste("Vídeo: exportar no padrão Meta e passar na checagem", ok and ok2 and "PRONTO PARA A META" in r2.stdout, r2.stdout.strip().splitlines()[-1])
            # montar animatic a partir de cenas
            from PIL import Image
            for i, c in enumerate([(200, 80, 80), (80, 160, 90)]):
                Image.new("RGB", (1080, 1920), c).save(tmp / f"cena{i}.png")
            (tmp / "roteiro.yaml").write_text("formato: 9x16\nnarracao: fala.wav\ncenas:\n"
                                              "  - {imagem: cena0.png, duracao: 2.5, texto: 'Gancho'}\n"
                                              "  - {imagem: cena1.png, duracao: 2.5, texto: 'CTA'}\n", encoding="utf-8")
            ok, r = py("video_pipeline.py", "montar", str(tmp / "roteiro.yaml"))
            mont = ops_dir / OP / "criativos" / "videos" / "roteiro.mp4"
            dm = json.loads(py("video_pipeline.py", "info", str(mont))[1].stdout) if mont.exists() else {}
            teste("Vídeo: montar animatic (cenas + texto + narração)", ok and dm.get("audio") and abs(dm.get("duracao", 0) - 5) < 0.3,
                  f"{dm.get('duracao', 0):.2f}s, áudio={dm.get('audio')}" if dm else (r.stderr or "")[-200:])

        # ---------- estáticos ----------
        ok, r = py("criativo_estatico.py", "--titulo", "Fotos lindas sem sair de casa", "--texto", "Pronto em até 6h",
                   "--cta", "Quero o meu", "--selo", "+3.000", "--id", "T01-A")
        pngs = sorted((ops_dir / OP / "criativos" / "estaticos" / "T01-A").glob("*.png"))
        from PIL import Image
        tam = [Image.open(p).size for p in pngs]
        teste("Estáticos: 3 formatos com tamanhos da Meta", ok and sorted(tam) == sorted([(1080, 1350), (1080, 1080), (1080, 1920)]), str(tam))
        lote = ops_dir / OP / "criativos" / "briefs" / "lote.yaml"
        lote.write_text("criativos:\n  - {id: T02-A, titulo: 'Variação A', cta: 'Saiba mais'}\n  - {id: T02-B, titulo: 'Variação B', texto: 'Outro texto'}\n", encoding="utf-8")
        ok, r = py("criativo_estatico.py", "--lote", str(lote), "--formatos", "4x5")
        teste("Estáticos: lote YAML", ok and "2 arquivo(s)" in r.stdout)

        # ---------- lucro ----------
        ok, r = py("lucro.py", "conta", "--gasto", "420", "--vendas", "18", "--ticket", "34.90", "--operacao", OP)
        teste("Lucro: conta com imposto de 13,85%", ok and "R$ 150,03" in r.stdout and "R$ 30,65" in r.stdout)
        csv = ops_dir / OP / "campanhas" / "dados" / "gerenciador.csv"
        csv.write_text("Nome da campanha;Valor usado (BRL);Resultados\nCT1 SELFIE;300,00;15\nCT2 AMIGAS;250,00;4\n", encoding="utf-8")
        ok, r = py("lucro.py", "csv", str(csv), "--ticket", "34.90", "--salvar")
        teste("Lucro: lê CSV do Gerenciador e salva análise", ok and "CT1 SELFIE" in r.stdout and "vermelha" in r.stdout
              and any((ops_dir / OP / "campanhas" / "analises").glob("lucro-*.md")))

        # ---------- página ----------
        pag = ops_dir / OP / "paginas"
        (pag / "ok.html").write_text("<html><head><title>X</title><meta name='viewport' content='width=device-width'>"
                                     "<script>fbq('init','1')</script></head><body><h1>Oferta</h1>"
                                     "<img src='https://x/y.png' alt='a'><a href='https://pay.zuptos.com/x'>Quero comprar</a></body></html>", encoding="utf-8")
        (pag / "ruim.html").write_text("<html><body><p>[PREENCHER depoimento]</p><p>Cura garantida</p>"
                                       "<img src='nao-existe.png'></body></html>", encoding="utf-8")
        ok1, r1 = py("checar_pagina.py", str(pag / "ok.html"), "--pixel")
        ok2, r2 = py("checar_pagina.py", str(pag / "ruim.html"), ok=(1,))
        teste("Página: aprova página correta e reprova a com problemas", ok1 and ok2 and "marcador pendente" in r2.stdout
              and "arquivo inexistente" in r2.stdout and "cura" in r2.stdout.lower())

        # ---------- isolamento ----------
        ok, r = py("operacao.py", "verificar")
        teste("Operações: estrutura completa e sem vazamento", ok, r.stdout.strip().splitlines()[-1])
        hook = RAIZ / ".claude" / "hooks" / "guarda_operacao.py"
        outra = next(iter(protegidas), None)
        if outra:
            ok, r = rodar([PY, str(hook)], ok_codes=(2,), entrada=json.dumps(
                {"tool_name": "Write", "tool_input": {"file_path": str(ops_dir / outra / "x.md")}, "cwd": str(RAIZ)}))
            teste(f"Hook bloqueia gravação em '{outra}' com '{OP}' ativa", ok, r.stderr.strip()[:90])
        ok, r = rodar([PY, str(hook)], entrada=json.dumps(
            {"tool_name": "Write", "tool_input": {"file_path": str(ops_dir / OP / "x.md")}, "cwd": str(RAIZ)}))
        teste("Hook libera gravação na operação ativa", ok)
        ok, r = rodar([PY, "scripts/checar_ambiente.py", "--json"], ok_codes=(0, 1))
        dados = json.loads(r.stdout)
        faltas = [i["nome"] for i in dados["itens"] if i["status"] == "FALTA"]
        teste("Ambiente: itens obrigatórios presentes", not faltas, ", ".join(faltas) or dados["sistema"])
    finally:
        if (ops_dir / OP).exists():
            shutil.rmtree(ops_dir / OP)
        if ativa_antes:
            (RAIZ / ".operacao-ativa").write_text(ativa_antes + "\n", encoding="utf-8")
        elif (RAIZ / ".operacao-ativa").exists():
            (RAIZ / ".operacao-ativa").unlink()

    depois = {p.name: assinatura(p) for p in ops_dir.iterdir() if p.is_dir() and p.name in protegidas}
    teste("Lumi, Biblioteca e demais operações intactas após os testes", depois == protegidas,
          ", ".join(f"{k}: {len(v)} arquivos" for k, v in protegidas.items()))
    teste("Operação de teste removida", not (ops_dir / OP).exists())

    falhas = [n for n, ok, _ in resultados if not ok]
    print(f"\n{len(resultados) - len(falhas)}/{len(resultados)} testes passaram em {time.time() - t0:.0f}s")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
