---
name: analise-campanha-lucro
description: "Analisar campanhas da Meta por lucro real, não só por custo por compra, descontando o imposto de 13,85% sobre o gasto, taxa da plataforma e custo de entrega, e cruzando com vendas reais do ZapData, Zuptos ou checkout. Use quando a pessoa pedir para analisar campanhas, dizer o que pausar, manter, duplicar ou escalar, calcular lucro ou ler um relatório do Gerenciador."
---

# Análise de campanha por lucro

Saída: `operacoes/<ativa>/campanhas/analises/`.

## Fonte dos dados (nesta ordem)

1. Vendas reais (ZapData, Zuptos, Mercado Pago): exportação da pessoa em `campanhas/dados/`.
2. Gerenciador de Anúncios: conector oficial da Meta (se conectado) ou CSV exportado em `campanhas/dados/`.
3. Pixel: só como indicativo; desconfie se a qualidade de correspondência for baixa.

## Passos

1. Rode `python scripts/lucro.py csv campanhas/dados/<arquivo>.csv [--ticket X] --salvar`.
2. Leia por zona: **verde** (lucro e CPA ≤ 80% do equilíbrio), **amarela** (lucro, mas perto do limite), **vermelha** (prejuízo).
3. Confiabilidade: amostra pequena (menos de 10 vendas) é inconclusiva; diga isso antes de recomendar.
4. Para cada campanha: uma ação (manter, pausar, reduzir 20%, duplicar, testar criativo novo) com o motivo em números.
5. Criativos: taxa de gancho (visualização de 3 s ÷ impressões), CTR do link, custo por conversa (X1).

## Regras

- Nenhuma ação na conta sem a pessoa aprovar o antes e depois.
- Não aumentar gasto total sem sinal de prontidão e sem capacidade de entrega.
- Registrar o resultado em `resultados.md` da operação.
