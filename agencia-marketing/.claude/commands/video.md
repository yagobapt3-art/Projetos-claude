---
description: Edita um vídeo (HDR→SDR, legenda, formatos, animações) e exporta no padrão da Meta
argument-hint: "caminho do vídeo + o que fazer"
---

Pedido: $ARGUMENTS

Use o agente `produtor-audiovisual` com a skill `fabrica-criativos`. Ordem padrão para gravação bruta:
`video_pipeline.py info` → `hdr-sdr` (se HDR) → `legendar` → `formatos` → animações (skill `hyperframes`, se pedido) → `exportar` → `checar`.
Nunca cortar a duração original. Informe a duração antes e depois.
