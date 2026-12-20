---
description: Começa uma oferta nova na operação ativa e roda o fluxo completo com a equipe, com portões de aprovação
argument-hint: "\"nome da oferta\" [nicho, país, preço]"
---

Oferta: $ARGUMENTS

1. Confirme a operação (`python scripts/operacao.py atual`); se não houver, pergunte qual.
2. Crie a pasta: `python scripts/novo_projeto.py oferta "<nome>"`.
3. Peça ao agente `coordenador` o plano em `ofertas/<oferta>/plano.md`.
4. Execute o plano chamando um especialista por etapa: agente `minerador-ofertas` → agente `pesquisador-publico` → agente `engenheiro-reverso` → agente `estrategista-oferta`, e pare para a pessoa aprovar a oferta.
5. Depois da aprovação: agente `copywriter` → agente `revisor-copy` → agente `diretor-criativo` → agente `revisor-compliance`.
Ao fim de cada etapa diga o arquivo gerado e o próximo passo. Nada pago sem "sim".
