#!/usr/bin/env python3
"""Confere se o computador tem tudo que a agência usa (Windows, macOS ou Linux).

  python scripts/checar_ambiente.py          # tabela legível
  python scripts/checar_ambiente.py --json   # para o comando /ferramentas

Obrigatórios (reprovam se faltarem): Python 3.10+, Pillow, PyYAML, FFmpeg com libx264 e legendas,
ffprobe, Node 22+, Claude Code.
Recomendados (avisam): faster-whisper e o modelo baixado, Tesseract com português, HyperFrames,
Git, Chrome/Chromium para renderizar HyperFrames.
Chaves de serviços pagos: só diz se o nome existe no .env, nunca mostra o valor.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

from agencia_comum import RAIZ, achar_ffmpeg, achar_ffprobe, achar_tesseract, listar_operacoes, operacao_ativa

CHAVES = {
    "ELEVENLABS_API_KEY": "voz (ElevenLabs) — pago",
    "VARG_API_KEY": "vídeo com ator de IA (varg) — pago",
    "OPENROUTER_API_KEY": "imagens de IA (OpenRouter) — pago",
    "SCRAPECREATORS_API_KEY": "mineração por API (ScrapeCreators) — pago",
    "APIFY_TOKEN": "Biblioteca de Anúncios em lote (Apify) — pago",
    "META_MODEL_API_KEY": "Muse Video/Image (Meta) — pago",
    "META_ACCESS_TOKEN": "Marketing API da Meta (alternativa ao conector) — grátis, requer app",
    "HEYGEN_API_KEY": "avatar HeyGen no HyperFrames — pago, opcional",
}


def saida(cmd: list[str], timeout=30) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace",
                           shell=(os.name == "nt" and not cmd[0].lower().endswith(".exe")))
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return f"__erro__ {e}"


def versao(texto: str) -> str:
    m = re.search(r"(\d+\.\d+(?:\.\d+)?)", texto or "")
    return m.group(1) if m else ""


def item(nome, ok, detalhe, obrigatorio=True, correcao=""):
    return {"nome": nome, "status": "OK" if ok else ("FALTA" if obrigatorio else "AVISO"),
            "detalhe": detalhe, "obrigatorio": obrigatorio, "correcao": "" if ok else correcao}


def checar() -> list[dict]:
    win = os.name == "nt"
    r = []
    v = sys.version_info
    r.append(item("Python", v >= (3, 10), f"{platform.python_version()} ({sys.executable})", True,
                  "winget install Python.Python.3.12"))
    for mod, pip, obrig in (("PIL", "pillow", True), ("yaml", "pyyaml", True), ("faster_whisper", "faster-whisper", False),
                            ("imageio_ffmpeg", "imageio-ffmpeg", False)):
        try:
            m = __import__(mod)
            r.append(item(f"Python: {pip}", True, getattr(m, "__version__", "instalado"), obrig))
        except ImportError:
            r.append(item(f"Python: {pip}", False, "não instalado", obrig, "pip install -r requirements.txt"))

    try:
        ff = achar_ffmpeg()
        t = saida([ff, "-hide_banner", "-buildconf"])
        filtros = saida([ff, "-hide_banner", "-filters"])
        tem264 = "libx264" in t or "libx264" in saida([ff, "-hide_banner", "-encoders"])
        temsub = " subtitles " in filtros
        temz = " zscale " in filtros
        r.append(item("FFmpeg", tem264 and temsub, f"{versao(saida([ff, '-version']))} | libx264={'sim' if tem264 else 'não'} "
                      f"| legendas={'sim' if temsub else 'não'} | zscale(HDR)={'sim' if temz else 'não'} ({ff})", True,
                      "winget install Gyan.FFmpeg (versão full)"))
    except Exception as e:
        r.append(item("FFmpeg", False, str(e), True, "winget install Gyan.FFmpeg"))
    fp = achar_ffprobe()
    r.append(item("ffprobe", bool(fp), fp or "não encontrado", True, "vem junto com o FFmpeg completo"))

    node = shutil.which("node")
    nv = versao(saida([node, "--version"])) if node else ""
    r.append(item("Node.js", bool(nv) and int(nv.split(".")[0]) >= 22, f"{nv or 'não encontrado'}", True,
                  "winget install OpenJS.NodeJS.LTS"))
    cl = shutil.which("claude")
    r.append(item("Claude Code", bool(cl), versao(saida([cl, "--version"])) if cl else "não encontrado", True,
                  "npm install -g @anthropic-ai/claude-code (ou o instalador oficial)"))
    git = shutil.which("git")
    r.append(item("Git", bool(git), versao(saida([git, "--version"])) if git else "não encontrado", False, "winget install Git.Git"))

    tes = achar_tesseract()
    if tes:
        langs = saida([tes, "--list-langs"])
        tem_por = "por" in langs.split()
        r.append(item("Tesseract (OCR)", tem_por, f"{versao(saida([tes, '--version']))} | idiomas: "
                      f"{' '.join(l for l in langs.split() if len(l) == 3)}", False,
                      "instale o pacote de idioma português (por.traineddata)"))
    else:
        r.append(item("Tesseract (OCR)", False, "não encontrado", False, "winget install UB-Mannheim.TesseractOCR"))

    hf = shutil.which("hyperframes")
    hv = versao(saida([hf, "--version"])) if hf else ""
    r.append(item("HyperFrames", bool(hv), hv or "não instalado (npx baixa na hora)", False, "npm install -g hyperframes"))
    navegador = [p for p in ([r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] if win else
                             ["/opt/pw-browsers", "/usr/bin/chromium", "/usr/bin/google-chrome",
                              "/Applications/Google Chrome.app"]) if Path(p).exists()]
    r.append(item("Navegador para render", bool(navegador), navegador[0] if navegador else "não encontrado", False,
                  "instale o Google Chrome"))

    cache = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    modelos = sorted(p.name.replace("models--Systran--faster-whisper-", "") for p in cache.glob("models--Systran--faster-whisper-*")) if cache.exists() else []
    r.append(item("Modelos Whisper baixados", bool(modelos), ", ".join(modelos) or "nenhum (baixa no primeiro uso, ~0,5–1,5 GB)", False,
                  "python -c \"from faster_whisper import WhisperModel; WhisperModel('small')\""))

    env = RAIZ / ".env"
    nomes = set()
    if env.exists():
        for linha in env.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(\S+)", linha)
            if m and not m.group(2).startswith(("#", "\"\"", "''")):
                nomes.add(m.group(1))
    nomes |= {k for k in CHAVES if os.environ.get(k)}
    for k, desc in CHAVES.items():
        r.append(item(f"Chave {k}", k in nomes, desc + (" | configurada" if k in nomes else " | não configurada"), False,
                      "crie a conta no site oficial e coloque a chave no .env (modelo em config/.env.example)"))

    ops = listar_operacoes()
    r.append(item("Operações", bool(ops), f"{', '.join(ops)} | ativa: {operacao_ativa() or 'nenhuma'}", True,
                  "python scripts/novo_projeto.py operacao \"Nome\""))
    for arq in (".claude/settings.json", ".claude/hooks/guarda_operacao.py", "CLAUDE.md"):
        r.append(item(f"Arquivo {arq}", (RAIZ / arq).exists(), "presente" if (RAIZ / arq).exists() else "ausente", True,
                      "restaure o arquivo do repositório"))
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    res = checar()
    if a.json:
        print(json.dumps({"sistema": platform.platform(), "itens": res}, ensure_ascii=False, indent=1))
    else:
        print(f"Sistema: {platform.platform()}\n")
        for i in res:
            print(f"[{i['status']:5}] {i['nome']:32} {i['detalhe']}")
            if i["correcao"]:
                print(f"{'':8}→ {i['correcao']}")
    faltas = [i for i in res if i["status"] == "FALTA"]
    if not a.json:
        print(f"\n{'Tudo que é obrigatório está OK' if not faltas else str(len(faltas)) + ' item(ns) obrigatório(s) faltando'}")
    return 1 if faltas else 0


if __name__ == "__main__":
    sys.exit(main())
