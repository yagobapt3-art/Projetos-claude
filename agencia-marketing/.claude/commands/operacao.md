---
description: Mostra, troca ou cria a operação de trabalho (Lumi Studio, Biblioteca Neurovisual ou nova)
argument-hint: "[slug | nova \"Nome\" | verificar]"
---

Pedido: $ARGUMENTS

Siga a skill `gestao-operacoes`.
- Sem argumento: rode `python scripts/operacao.py listar` e diga qual está ativa.
- Com um slug existente: rode `python scripts/operacao.py ativar <slug>` e resuma em 3 linhas a ficha da operação (`operacao.yaml`).
- `nova "Nome"`: pergunte mercado, idioma e modelo de venda se não vierem no pedido; rode `python scripts/novo_projeto.py operacao "Nome" --mercado .. --idioma .. --modelo ..`, ative e liste o que falta preencher.
- `verificar`: rode `python scripts/operacao.py verificar` e explique qualquer erro.
