---
name: compliance-br
description: "Revisar anúncios, páginas, vídeos e mensagens contra as políticas da Meta, o CDC, o CONAR, a LGPD e as regras de nicho de saúde no Brasil, emitindo veredito aprovado, aprovado com ajustes ou reprovado. Use antes de publicar qualquer peça, ou quando a pessoa perguntar se algo pode ser reprovado, bloquear a conta ou dar problema legal. Complementa a skill compliance-checker (focada nos EUA)."
---

# Compliance Brasil

Saída: `operacoes/<ativa>/ofertas/<oferta>/09-revisao/` ou `criativos/` ao lado da peça, arquivo `<peca>.compliance.md`.

## Checklist

| Área | Reprova se |
|---|---|
| Meta: atributos pessoais | fala diretamente da condição da pessoa ("Você tem ansiedade?", "Seu filho autista…") |
| Meta: saúde | promessa de cura, antes e depois de corpo, resultado garantido |
| Meta: IA | conteúdo realista gerado por IA sem rótulo quando exigido; pessoa real imitada |
| Depoimento | inventado, de IA, ou sem autorização de quem aparece |
| CDC | preço "de" falso, escassez falsa, sem informação de garantia de 7 dias |
| CONAR | comparação enganosa, apelo a criança como consumidora |
| LGPD | foto, voz ou dado de cliente sem consentimento; lista de clientes sem aviso |
| Direito autoral | texto, imagem, música ou marca de terceiro |

## Veredito

```
VEREDITO: APROVADO | APROVADO COM AJUSTES | REPROVADO
Problemas: (trecho → regra → correção sugerida)
```
Reprovação bloqueia a peça até nova revisão. Na dúvida, reprova e explica.

## Limites

Não é parecer jurídico. Caso sério (processo, notificação, conta bloqueada) → advogado.
