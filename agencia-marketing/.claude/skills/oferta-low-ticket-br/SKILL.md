---
name: oferta-low-ticket-br
description: "Modelar e desenhar ofertas low ticket para o Brasil e mercados hispânicos, com mecanismo próprio, pilha de valor, order bump, upsell, downsell, garantia e conta de lucro com o imposto de 13,85% sobre anúncios. Use quando a pessoa pedir para modelar uma oferta, criar produto de entrada, definir preço, bump, upsell ou downsell, ou calcular o CPA de equilíbrio de uma oferta."
---

# Oferta low ticket (Brasil e hispânicos)

Saída: `operacoes/<ativa>/ofertas/<oferta>/04-oferta/oferta.md`. Use também a skill `offers` (pilha de valor) e o `resumo-oferta.md`.

## Estrutura

1. **Transformação**: de onde para onde o cliente vai, em uma frase.
2. **Mecanismo com nome**: o "como" diferente do concorrente (ex.: "Rotina em 3 Imagens").
3. **Produto principal**: formato, entregáveis, preço de entrada (R$ 17 a R$ 47 é a faixa usual).
4. **Order bump**: complemento natural, 30% a 60% do preço principal, uma frase de oferta.
5. **Upsell e downsell**: oferta maior logo após a compra; downsell se recusar.
6. **Garantia**: 7 dias (exigência legal do direito de arrependimento) ou maior, sem letra miúda.
7. **Escassez**: só a verdadeira.

## Conta obrigatória

```
python scripts/lucro.py equilibrio --ticket <preço médio com bump>
```
Mostre o CPA de equilíbrio e o CPA meta (80% do equilíbrio). Taxas e custo vêm de `operacao.yaml`; se estiverem zeradas, avise que o número está otimista.

## Mercados hispânicos

Moeda local, meio de pagamento local (México: OXXO e SPEI; Colômbia: PSE), tom por país. Tradução revisada por nativo antes de anunciar.

## Limites

Nicho de saúde: sem promessa de cura ou resultado garantido. Preço "de" só se foi praticado.
