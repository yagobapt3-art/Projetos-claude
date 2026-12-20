---
description: Analisa campanhas da Meta por lucro real e recomenda ações (sem mexer na conta)
argument-hint: "arquivo CSV em campanhas/dados ou período"
---

Pedido: $ARGUMENTS

Use o agente `gestor-trafego` (skill `analise-campanha-lucro`).
Dados: conector da Meta, se conectado; senão o CSV indicado em `campanhas/dados/`. Rode `python scripts/lucro.py csv <arquivo> --salvar`.
Entregue: tabela por zona, uma ação por campanha com o motivo em números, e o que fica inconclusivo. Nenhuma ação na conta sem aprovação.
