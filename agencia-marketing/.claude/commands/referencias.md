---
description: Laboratório de referências - importa, analisa (cenas, falas, texto, cortes) e combina criativos
argument-hint: "importar <arquivos> | analisar <id|todos> | listar | combinar <ids> --nome X"
---

Pedido: $ARGUMENTS

Use o agente `engenheiro-reverso` com a skill `laboratorio-referencias`, na operação ativa.
Depois de `python scripts/laboratorio.py analisar`, preencha a leitura do criativo no `analise.md` olhando o storyboard e os quadros.
Para combinar, o agente `diretor-criativo` transforma a combinação em brief.
