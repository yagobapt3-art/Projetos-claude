"""Funções comuns aos scripts da agência (não é um comando; é importado pelos outros).

Regra central: todo arquivo de uma operação fica em operacoes/<slug>/ e nenhum
script escreve fora da operação ativa, a não ser que receba --operacao.
"""
from __future__ import annotations

import datetime as _dt
import os
import re
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
OPERACOES = RAIZ / "operacoes"
MODELO = OPERACOES / "_modelo"
ARQ_ATIVA = RAIZ / ".operacao-ativa"
SLUG_OK = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}$")

# Saída em UTF-8 também no terminal do Windows.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


class ErroAgencia(Exception):
    """Erro com mensagem pronta para o usuário."""


def slugificar(texto: str) -> str:
    import unicodedata

    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:48]


def listar_operacoes() -> list[str]:
    if not OPERACOES.exists():
        return []
    return sorted(
        p.name for p in OPERACOES.iterdir()
        if p.is_dir() and not p.name.startswith(("_", ".")) and (p / "operacao.yaml").exists()
    )


def operacao_ativa() -> str | None:
    if ARQ_ATIVA.exists():
        slug = ARQ_ATIVA.read_text(encoding="utf-8").strip()
        if slug in listar_operacoes():
            return slug
    return None


def resolver_operacao(slug: str | None) -> str:
    """Devolve o slug pedido ou o ativo; falha com mensagem clara se não houver."""
    slug = slug or operacao_ativa()
    if not slug:
        raise ErroAgencia(
            "Nenhuma operação ativa. Rode: python scripts/operacao.py ativar <slug> "
            f"(existentes: {', '.join(listar_operacoes()) or 'nenhuma'})"
        )
    if slug not in listar_operacoes():
        raise ErroAgencia(f"Operação '{slug}' não existe. Existentes: {', '.join(listar_operacoes())}")
    return slug


def pasta_operacao(slug: str | None = None) -> Path:
    return OPERACOES / resolver_operacao(slug)


def carregar_yaml(caminho: Path) -> dict:
    import yaml

    if not caminho.exists():
        return {}
    return yaml.safe_load(caminho.read_text(encoding="utf-8")) or {}


def config_operacao(slug: str | None = None) -> dict:
    return carregar_yaml(pasta_operacao(slug) / "operacao.yaml")


def identidade_visual(slug: str | None = None) -> dict:
    return carregar_yaml(pasta_operacao(slug) / "marca" / "identidade.yaml")


def dentro_de(caminho: Path, pasta: Path) -> bool:
    try:
        caminho.resolve().relative_to(pasta.resolve())
        return True
    except ValueError:
        return False


def registrar_historico(slug: str, texto: str) -> None:
    arq = OPERACOES / slug / "historico.md"
    agora = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    with arq.open("a", encoding="utf-8") as f:
        f.write(f"- {agora} — {texto}\n")


def _achar_winget(nome: str) -> str | None:
    """No Windows, acha o FFmpeg do winget mesmo quando o PATH do terminal ainda não foi atualizado."""
    if os.name != "nt":
        return None
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    cands = [base / "Links" / f"{nome}.exe"] + sorted((base / "Packages").glob(f"Gyan.FFmpeg*/*/bin/{nome}.exe"), reverse=True)
    return next((str(c) for c in cands if c.exists()), None)


def achar_ffmpeg() -> str:
    """FFmpeg do sistema; se não houver, o que vem com imageio-ffmpeg."""
    exe = shutil.which("ffmpeg") or _achar_winget("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise ErroAgencia("FFmpeg não encontrado. Instale (Windows: winget install Gyan.FFmpeg) ou pip install imageio-ffmpeg")


def achar_ffprobe() -> str | None:
    exe = shutil.which("ffprobe") or _achar_winget("ffprobe")
    if exe:
        return exe
    ff = Path(achar_ffmpeg())
    cand = ff.with_name(ff.name.replace("ffmpeg", "ffprobe"))
    return str(cand) if cand.exists() else None


def achar_tesseract() -> str | None:
    exe = shutil.which("tesseract")
    if exe:
        return exe
    for c in (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
        if os.path.exists(c):
            return c
    return None


def falhar(msg: str, codigo: int = 1) -> None:
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(codigo)
