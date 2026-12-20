---
description: Cria, audita ou corrige uma página de vendas (HTML ou prompt para o Lovable)
argument-hint: "criar | auditar <arquivo ou link> | lovable"
---

Pedido: $ARGUMENTS

Use o agente `construtor-paginas` (skill `pagina-vendas-low-ticket`). Toda página termina com `python scripts/checar_pagina.py <arquivo> --pixel` = APROVADA.
Auditoria de link: `python scripts/checar_pagina.py <url>` + leitura da estrutura. Publicar no Lovable só com "sim".
