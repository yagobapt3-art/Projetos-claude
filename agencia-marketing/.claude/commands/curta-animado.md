---
description: Roteiriza um curta animado ou cenas ilustrativas e prepara a produção (local ou por IA)
argument-hint: "tema, duração, formato"
---

Pedido: $ARGUMENTS

1. Agente `roteirista-animacao`: bíblia de personagens e tabela de cenas (skill `roteiro-curta-animado`).
2. Agente `produtor-audiovisual`: animatic local com `video_pipeline.py montar` ou, com "sim" e custo mostrado, geração por IA (skill `muse-video-meta`, skill `varg-ai`).
3. Agente `revisor-compliance` antes de publicar.
