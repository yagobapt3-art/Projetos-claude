---
name: gestao-operacoes
description: "Regras e passos para trabalhar com operações independentes (Lumi Studio, Biblioteca Neurovisual e novas). Use sempre que a tarefa citar uma operação, marca, produto ou cliente, ao trocar de operação, ao criar uma operação nova ou ao comparar operações. Garante que referências, público, identidade, concorrentes, histórico e resultados de uma operação nunca se misturem com os de outra."
---

# Gestão de operações

Cada operação é um mundo fechado em `operacoes/<slug>/`:

| Pasta ou arquivo | O que guarda |
|---|---|
| `operacao.yaml` | ficha: modelo de venda, mercado, moeda, imposto, taxas, contas (sem token) |
| `marca/tom-de-marca.md` | como a marca fala; manda sobre qualquer regra genérica de copy |
| `marca/identidade.yaml` | cores, fontes, logo, estilo de imagem (lido pelos scripts) |
| `publico/publico.md` | quem compra, dores, desejos, objeções |
| `concorrentes/concorrentes.md` | concorrentes e o que cada um faz |
| `ofertas/<oferta>/` | uma pasta por oferta, com etapas 01 a 10 |
| `referencias/` | laboratório: entrada, análises, combinações |
| `criativos/` | briefs, copies, estáticos, vídeos, exportados |
| `paginas/`, `campanhas/` | páginas e dados ou análises de campanha |
| `historico.md`, `resultados.md` | o que foi feito e o que deu resultado |

## Antes de qualquer tarefa

1. Descubra a operação: `python scripts/operacao.py atual`.
2. Se a pessoa citou outra operação, ative-a: `python scripts/operacao.py ativar <slug>` (ou o comando `/operacao <slug>`).
3. Se não houver operação ativa e a tarefa não deixar claro qual é, pergunte. Não chute.
4. Leia `operacao.yaml`, `marca/tom-de-marca.md` e `publico/publico.md` da operação ativa antes de escrever qualquer copy.

## Regras de isolamento

- Leia e grave só dentro de `operacoes/<ativa>/`. O hook `guarda_operacao.py` bloqueia gravação em outra operação.
- Nunca copie público, tom, depoimento, referência ou resultado de uma operação para outra.
- Comparar operações só quando a pessoa pedir, e a comparação vai para o chat ou para `docs/`, nunca para dentro de uma das operações.
- Aprendizado que vale para todas (ex.: regra da Meta) vai para `docs/aprendizados-gerais.md`, sem dados de cliente.

## Criar uma operação nova

```
python scripts/novo_projeto.py operacao "Nome" --mercado MX --idioma es-MX --modelo "página + checkout"
python scripts/operacao.py ativar <slug>
python scripts/operacao.py verificar
```
Depois preencha, com a pessoa, `operacao.yaml`, `marca/` e `publico/`. A operação nasce vazia: nada é herdado das outras.

## Criar uma oferta dentro da operação

`python scripts/novo_projeto.py oferta "Nome da oferta"`. Cria `ofertas/<slug>/01-mineracao` … `10-trafego` e `resumo-oferta.md`.

## Ao terminar uma tarefa

Os scripts já registram no `historico.md`. Se você produziu algo sem script, acrescente uma linha ao histórico da operação ativa.
