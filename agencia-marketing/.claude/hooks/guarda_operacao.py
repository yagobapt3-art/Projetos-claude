#!/usr/bin/env python3
"""Hook PreToolUse do Claude Code: impede gravar arquivos de uma operação que não é a ativa.

Recebe no stdin o JSON da ferramenta (Write, Edit, MultiEdit, NotebookEdit).
- Arquivo dentro de operacoes/<slug>/ com <slug> diferente da operação ativa → bloqueia (exit 2).
- Arquivo dentro de operacoes/<slug>/ sem operação ativa → bloqueia e pede para ativar.
- operacoes/_modelo e qualquer arquivo fora de operacoes/ → libera.
Para trabalhar em outra operação: /operacao <slug> (ou python scripts/operacao.py ativar <slug>).
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
OPERACOES = (RAIZ / "operacoes").resolve()

# No Windows, entrada e saída em UTF-8 (senão acentos chegam trocados ao Claude Code).
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main() -> int:
    try:
        dados = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
    except Exception:
        return 0
    entrada = dados.get("tool_input") or {}
    caminho = entrada.get("file_path") or entrada.get("notebook_path")
    if not caminho:
        return 0
    p = Path(caminho)
    if not p.is_absolute():
        p = Path(dados.get("cwd") or RAIZ) / p
    try:
        rel = p.resolve().relative_to(OPERACOES)
    except ValueError:
        return 0
    if not rel.parts:
        return 0
    alvo = rel.parts[0]
    if alvo.startswith(("_", ".")):
        return 0
    ativa_arq = RAIZ / ".operacao-ativa"
    ativa = ativa_arq.read_text(encoding="utf-8").strip() if ativa_arq.exists() else ""
    if not ativa:
        print(f"Bloqueado: nenhuma operação ativa. Ative '{alvo}' com /operacao {alvo} antes de gravar em operacoes/{alvo}/.",
              file=sys.stderr)
        return 2
    if alvo != ativa:
        print(f"Bloqueado para não misturar operações: a operação ativa é '{ativa}', e este arquivo é de '{alvo}'. "
              f"Se a pessoa pediu trabalho em '{alvo}', rode /operacao {alvo} primeiro.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
