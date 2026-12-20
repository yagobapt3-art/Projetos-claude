---
name: pagina-vendas-low-ticket
description: "Criar, auditar e corrigir páginas de vendas low ticket (HTML próprio ou prompt para o Lovable), com estrutura de conversão, prova cedo, mecanismo, bullets, quebra de objeções, ancoragem, garantia, FAQ, Pixel da Meta e checagem automática antes de publicar. Use quando a pessoa pedir página de vendas, landing page, auditar ou corrigir uma página, ou prompt para o Lovable."
---

# Página de vendas low ticket

Saída: `operacoes/<ativa>/paginas/` (HTML) ou `paginas/prompt-lovable.md`.

## Estrutura (ordem)

1. Topo: promessa + demonstração do produto + botão (4 versões de topo para teste A/B: demonstração, comparação, pronto para usar, resultado direto).
2. Prova logo cedo (depoimentos reais com autorização).
3. Dor verdadeira e o custo de continuar igual.
4. Mecanismo com nome.
5. O que recebe (bullets concretos; use `direct-response-copy` e `landing-page-copy`).
6. Quebra das 4 objeções principais (de `publico/publico.md`).
7. Oferta: pilha de valor, ancoragem honesta, preço, bump.
8. Garantia.
9. Quem está por trás.
10. FAQ e botão final.

## Técnica

- Celular primeiro (viewport, botões grandes, fonte 16px+).
- Pixel da Meta: PageView, ViewContent, InitiateCheckout no botão; Purchase vem do checkout (ver `pixel-capi`).
- Antes de entregar: `python scripts/checar_pagina.py <arquivo.html> --pixel` precisa dar APROVADA.
- Lovable: publicar gasta créditos do plano da pessoa → mostrar e esperar "sim".

## Limites

Sem marcador pendente, sem depoimento inventado, sem promessa de saúde.
