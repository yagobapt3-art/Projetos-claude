#!/usr/bin/env python3
"""Edição local de vídeo para anúncios (FFmpeg + faster-whisper). Nada aqui usa serviço pago.

Regra da casa: nenhum comando corta a duração da gravação original. Formatos novos são feitos
com fundo desfocado (não com corte), e a legenda é queimada por cima.

  python scripts/video_pipeline.py info    video.mp4
  python scripts/video_pipeline.py hdr-sdr video_iphone.mov            # HDR do iPhone → cor normal (SDR)
  python scripts/video_pipeline.py transcrever video.mp4 [--modelo small] [--idioma pt]
  python scripts/video_pipeline.py legendar video.mp4 [--modelo small] [--palavras 3] [--srt pronto.srt]
  python scripts/video_pipeline.py formatos video.mp4 [--formatos 9x16,4x5,1x1]
  python scripts/video_pipeline.py exportar video.mp4                   # padrão Meta Ads
  python scripts/video_pipeline.py checar  video.mp4                    # confere contra as specs da Meta
  python scripts/video_pipeline.py montar  roteiro.yaml                 # animatic a partir de cenas

Saída padrão: operacoes/<ativa>/criativos/videos/ (ou --saida PASTA).

roteiro.yaml do "montar":
  formato: 9x16
  narracao: audio.mp3          # opcional
  musica: trilha.mp3           # opcional (fica em -18 dB)
  cenas:
    - {imagem: cena1.png, duracao: 3, texto: "Gancho"}
    - {video: take2.mp4, texto: "Prova"}          # duração do vídeo é mantida
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from agencia_comum import (ErroAgencia, achar_ffmpeg, achar_ffprobe, falhar, identidade_visual,
                           operacao_ativa, pasta_operacao, registrar_historico)

FORMATOS = {"9x16": (1080, 1920), "4x5": (1080, 1350), "1x1": (1080, 1080), "16x9": (1920, 1080)}
META = {"max_seg": 241 * 60, "max_bytes": 4 * 1024 ** 3, "fps_max": 60, "min_largura": 500}


def rodar(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise ErroAgencia("FFmpeg falhou:\n" + "\n".join(r.stderr.strip().splitlines()[-8:]))
    return r


def sondar(video: Path) -> dict:
    probe = achar_ffprobe()
    if probe:
        r = rodar([probe, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(video)])
        dados = json.loads(r.stdout)
    else:  # sem ffprobe: lê o cabeçalho pelo ffmpeg
        r = subprocess.run([achar_ffmpeg(), "-i", str(video)], capture_output=True, text=True, errors="replace")
        raise ErroAgencia("ffprobe não encontrado; instale o FFmpeg completo.\n" + r.stderr[-400:])
    v = next((s for s in dados["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in dados["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        raise ErroAgencia(f"{video.name} não tem trilha de vídeo")
    num, den = (v.get("avg_frame_rate") or "0/1").split("/")
    fps = float(num) / float(den) if float(den) else 0.0
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    w, h = int(v["width"]), int(v["height"])
    if abs(rot) in (90, 270):
        w, h = h, w
    return {
        "arquivo": str(video), "duracao": float(dados["format"].get("duration", 0)), "largura": w, "altura": h,
        "fps": round(fps, 3), "codec": v.get("codec_name"), "pix_fmt": v.get("pix_fmt"),
        "hdr": v.get("color_transfer") in ("smpte2084", "arib-std-b67"), "color_transfer": v.get("color_transfer"),
        "audio": bool(a), "audio_codec": a.get("codec_name") if a else None,
        "bytes": int(dados["format"].get("size", 0)), "bitrate": int(dados["format"].get("bit_rate", 0) or 0),
    }


def pasta_saida(args) -> Path:
    if getattr(args, "saida", None):
        p = Path(args.saida)
    else:
        p = pasta_operacao(getattr(args, "operacao", None)) / "criativos" / "videos"
    p.mkdir(parents=True, exist_ok=True)
    return p


def log(args, texto):
    try:
        op = getattr(args, "operacao", None) or operacao_ativa()
        if op and not getattr(args, "saida", None):
            registrar_historico(op, texto)
    except Exception:
        pass


# ---------- comandos ----------

def cmd_info(args):
    print(json.dumps(sondar(Path(args.video)), ensure_ascii=False, indent=2))


def cmd_hdr_sdr(args):
    v = Path(args.video)
    info = sondar(v)
    saida = pasta_saida(args) / f"{v.stem}_sdr.mp4"
    tonemap = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
               "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    base = [achar_ffmpeg(), "-y", "-i", str(v)]
    fim = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", str(saida)]
    try:
        rodar(base + ["-vf", tonemap] + fim)
    except ErroAgencia:
        # FFmpeg sem zscale: conversão mais simples, ainda corrige o "lavado"
        rodar(base + ["-vf", "colorspace=all=bt709:iall=bt2020:fast=1,format=yuv420p"] + fim)
    print(f"{'HDR convertido' if info['hdr'] else 'Vídeo já era SDR; regravado'}: {saida}")
    log(args, f"vídeo {v.name} convertido para SDR")


def transcrever(video: Path, modelo: str, idioma: str | None) -> list[dict]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ErroAgencia("faster-whisper não instalado: pip install -r requirements.txt")
    m = WhisperModel(modelo, device="cpu", compute_type="int8")
    segs, info = m.transcribe(str(video), language=idioma, word_timestamps=True, vad_filter=False)
    palavras = []
    for s in segs:
        for w in s.words or []:
            palavras.append({"inicio": round(w.start, 3), "fim": round(w.end, 3), "palavra": w.word.strip()})
    return palavras


def tempo_srt(t: float) -> str:
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def palavras_para_srt(palavras: list[dict], por_bloco: int) -> str:
    blocos, i = [], 0
    while i < len(palavras):
        grupo = palavras[i:i + por_bloco]
        blocos.append((grupo[0]["inicio"], grupo[-1]["fim"], " ".join(p["palavra"] for p in grupo)))
        i += por_bloco
    return "\n".join(f"{n}\n{tempo_srt(a)} --> {tempo_srt(b)}\n{t}\n" for n, (a, b, t) in enumerate(blocos, 1))


def cmd_transcrever(args):
    v = Path(args.video)
    palavras = transcrever(v, args.modelo, args.idioma)
    pasta = pasta_saida(args)
    (pasta / f"{v.stem}.palavras.json").write_text(json.dumps(palavras, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / f"{v.stem}.srt").write_text(palavras_para_srt(palavras, 8), encoding="utf-8")
    print(" ".join(p["palavra"] for p in palavras))
    print(f"\n{len(palavras)} palavras → {pasta / (v.stem + '.srt')}")


def cmd_legendar(args):
    v = Path(args.video).resolve()
    info = sondar(v)
    pasta = pasta_saida(args)
    if args.srt:
        srt = Path(args.srt).read_text(encoding="utf-8")
    else:
        srt = palavras_para_srt(transcrever(v, args.modelo, args.idioma), args.palavras)
    arq_srt = pasta / f"{v.stem}.legenda.srt"
    arq_srt.write_text(srt, encoding="utf-8")
    ident = {}
    try:
        ident = identidade_visual(getattr(args, "operacao", None))
    except ErroAgencia:
        pass
    destaque = (ident.get("cores") or {}).get("destaque", "#FFD400").lstrip("#")
    bgr = f"&H00{destaque[4:6]}{destaque[2:4]}{destaque[0:2]}"
    tam = max(12, int(info["altura"] / 1920 * 18))
    estilo = (f"FontName=Arial,FontSize={tam},Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
              f"BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV={int(info['altura'] * 0.022)},"
              f"SecondaryColour={bgr}")
    saida = pasta / f"{v.stem}_legendado.mp4"
    # caminho relativo evita o problema de escapar "C:\" no filtro subtitles do Windows
    rodar([achar_ffmpeg(), "-y", "-i", str(v), "-vf", f"subtitles={arq_srt.name}:force_style='{estilo}'",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "copy", "-movflags", "+faststart", str(saida)], cwd=pasta)
    dur = sondar(saida)["duracao"]
    print(f"Legendado: {saida} (duração {dur:.2f}s; original {info['duracao']:.2f}s)")
    log(args, f"vídeo {v.name} legendado")


def cmd_formatos(args):
    v = Path(args.video)
    info = sondar(v)
    pasta = pasta_saida(args)
    for fmt in [f.strip() for f in args.formatos.split(",") if f.strip()]:
        if fmt not in FORMATOS:
            raise ErroAgencia(f"Formato desconhecido: {fmt}")
        W, H = FORMATOS[fmt]
        filtro = (f"[0:v]split=2[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                  f"boxblur=40:2,eq=brightness=-0.08[fundo];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[frente];"
                  f"[fundo][frente]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[v]")
        saida = pasta / f"{v.stem}_{fmt}.mp4"
        cmd = [achar_ffmpeg(), "-y", "-i", str(v), "-filter_complex", filtro, "-map", "[v]"]
        cmd += ["-map", "0:a?", "-c:a", "aac", "-b:a", "128k"] if info["audio"] else []
        rodar(cmd + ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-movflags", "+faststart", str(saida)])
        print(f"{fmt}: {saida} ({sondar(saida)['duracao']:.2f}s)")
    log(args, f"vídeo {v.name} reformatado ({args.formatos})")


def checar_meta(info: dict) -> list[str]:
    p = []
    if info["codec"] not in ("h264", "hevc"):
        p.append(f"codec {info['codec']} (Meta recomenda H.264)")
    if info["pix_fmt"] not in ("yuv420p", "yuvj420p"):
        p.append(f"pix_fmt {info['pix_fmt']} (use yuv420p)")
    if info["hdr"]:
        p.append("vídeo em HDR: a cor sai lavada no feed; rode hdr-sdr")
    if info["duracao"] > META["max_seg"]:
        p.append("mais longo que 241 minutos")
    if info["bytes"] > META["max_bytes"]:
        p.append("maior que 4 GB")
    if info["fps"] > META["fps_max"]:
        p.append(f"{info['fps']} fps (máximo 60)")
    if min(info["largura"], info["altura"]) < META["min_largura"]:
        p.append(f"resolução baixa ({info['largura']}x{info['altura']})")
    if not info["audio"]:
        p.append("sem áudio (permitido, mas Reels e Stories rendem melhor com som)")
    elif info["audio_codec"] != "aac":
        p.append(f"áudio {info['audio_codec']} (use AAC)")
    prop = info["largura"] / info["altura"]
    if not any(abs(prop - w / h) < 0.02 for w, h in FORMATOS.values()):
        p.append(f"proporção {info['largura']}x{info['altura']} fora de 9:16, 4:5, 1:1 e 16:9")
    return p


def cmd_checar(args):
    info = sondar(Path(args.video))
    probs = checar_meta(info)
    print(f"{Path(args.video).name}: {info['largura']}x{info['altura']}, {info['duracao']:.2f}s, {info['fps']} fps, "
          f"{info['codec']}/{info['audio_codec']}, {info['bytes'] / 1e6:.1f} MB")
    for x in probs:
        print("PROBLEMA", x)
    print("PRONTO PARA A META" if not probs else f"{len(probs)} ponto(s) a corrigir (rode: exportar)")
    return 1 if probs else 0


def cmd_exportar(args):
    v = Path(args.video)
    info = sondar(v)
    saida = pasta_saida(args) / f"{v.stem}_meta.mp4"
    vf = "format=yuv420p" + (",fps=30" if info["fps"] > 60 or info["fps"] == 0 else "")
    cmd = [achar_ffmpeg(), "-y", "-i", str(v), "-vf", vf, "-c:v", "libx264", "-profile:v", "high",
           "-preset", "slow", "-crf", "19", "-maxrate", "12M", "-bufsize", "24M"]
    cmd += ["-c:a", "aac", "-b:a", "128k", "-ar", "48000"] if info["audio"] else ["-an"]
    rodar(cmd + ["-movflags", "+faststart", str(saida)])
    novo = sondar(saida)
    print(f"Exportado: {saida} ({novo['duracao']:.2f}s, {novo['bytes'] / 1e6:.1f} MB)")
    for x in checar_meta(novo):
        print("ATENÇÃO", x)
    log(args, f"vídeo {v.name} exportado para Meta")


def cmd_montar(args):
    import yaml

    roteiro = Path(args.roteiro)
    base = roteiro.parent
    r = yaml.safe_load(roteiro.read_text(encoding="utf-8"))
    W, H = FORMATOS[r.get("formato", "9x16")]
    ff = achar_ffmpeg()
    pasta = pasta_saida(args)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        partes = []
        for i, c in enumerate(r["cenas"]):
            out = tmp / f"cena{i:03d}.mp4"
            if c.get("imagem"):
                dur = float(c.get("duracao", 3))
                frames = int(dur * 30)
                rodar([ff, "-y", "-loop", "1", "-i", str(base / c["imagem"]), "-t", f"{dur}",
                       "-vf", f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
                              f"zoompan=z='min(zoom+0.0008,1.08)':d={frames}:s={W}x{H}:fps=30,format=yuv420p",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", str(out)])
            elif c.get("video"):
                rodar([ff, "-y", "-i", str(base / c["video"]),
                       "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", str(out)])
            else:
                raise ErroAgencia(f"Cena {i + 1} sem 'imagem' nem 'video'")
            if c.get("texto"):
                srt = tmp / f"t{i}.srt"
                d = sondar(out)["duracao"]
                srt.write_text(f"1\n{tempo_srt(0)} --> {tempo_srt(d)}\n{c['texto']}\n", encoding="utf-8")
                comtexto = tmp / f"cena{i:03d}t.mp4"
                rodar([ff, "-y", "-i", out.name, "-vf",
                       f"subtitles={srt.name}:force_style='FontName=Arial,FontSize=20,Bold=1,Outline=2,Alignment=2,MarginV=60'",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", comtexto.name], cwd=tmp)
                out = comtexto
            partes.append(out)
        lista = tmp / "lista.txt"
        lista.write_text("".join(f"file '{p.name}'\n" for p in partes), encoding="utf-8")
        juntos = tmp / "juntos.mp4"
        rodar([ff, "-y", "-f", "concat", "-safe", "0", "-i", lista.name, "-c", "copy", juntos.name], cwd=tmp)
        saida = pasta / f"{roteiro.stem}.mp4"
        cmd = [ff, "-y", "-i", str(juntos)]
        audios = []
        if r.get("narracao"):
            cmd += ["-i", str(base / r["narracao"])]
            audios.append(f"[{len(audios) + 1}:a]volume=1.0[a{len(audios)}]")
        if r.get("musica"):
            cmd += ["-stream_loop", "-1", "-i", str(base / r["musica"])]
            audios.append(f"[{len(audios) + 1}:a]volume=-18dB[a{len(audios)}]")
        if audios:
            mix = ";".join(audios) + ";" + "".join(f"[a{i}]" for i in range(len(audios))) + \
                  f"amix=inputs={len(audios)}:duration=first:normalize=0[aout]"
            cmd += ["-filter_complex", mix, "-map", "0:v", "-map", "[aout]", "-c:a", "aac", "-b:a", "128k", "-shortest"]
        rodar(cmd + ["-c:v", "copy", "-movflags", "+faststart", str(saida)])
    print(f"Montado: {saida} ({sondar(saida)['duracao']:.2f}s)")
    log(args, f"vídeo montado a partir de {roteiro.name}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--saida")
    comum.add_argument("--operacao")
    sub = p.add_subparsers(dest="cmd", required=True)
    for nome, f in (("info", cmd_info), ("hdr-sdr", cmd_hdr_sdr), ("checar", cmd_checar), ("exportar", cmd_exportar)):
        s = sub.add_parser(nome, parents=[comum])
        s.add_argument("video")
        s.set_defaults(f=f)
    for nome, f in (("transcrever", cmd_transcrever), ("legendar", cmd_legendar)):
        s = sub.add_parser(nome, parents=[comum])
        s.add_argument("video")
        s.add_argument("--modelo", default="small", help="tiny, base, small, medium (mais preciso, mais lento)")
        s.add_argument("--idioma", default="pt")
        s.add_argument("--palavras", type=int, default=3, help="palavras por legenda")
        s.add_argument("--srt", help="usar uma legenda pronta em vez de transcrever")
        s.set_defaults(f=f)
    s = sub.add_parser("formatos", parents=[comum])
    s.add_argument("video")
    s.add_argument("--formatos", default="9x16,4x5,1x1")
    s.set_defaults(f=cmd_formatos)
    s = sub.add_parser("montar", parents=[comum])
    s.add_argument("roteiro")
    s.set_defaults(f=cmd_montar)
    args = p.parse_args()
    try:
        sys.exit(args.f(args) or 0)
    except ErroAgencia as e:
        falhar(str(e))


if __name__ == "__main__":
    main()
