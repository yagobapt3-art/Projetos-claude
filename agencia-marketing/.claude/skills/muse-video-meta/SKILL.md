---
name: muse-video-meta
description: "Gerar vídeos curtos (4 a 30 s) e imagens com os modelos Muse Video e Muse Image da Meta para anúncios, com estimativa de custo antes de gerar. Use quando a pessoa pedir vídeo ou imagem gerada pela Meta, Muse, ou cenas de anúncio por IA da Meta. Serviço pago por uso; nunca gerar sem o 'sim' da pessoa."
---

# Muse Video e Muse Image (Meta)

Status: **depende de serviço pago e de chave** (`META_MODEL_API_KEY` no `.env`). A integração não foi testada com chave real.

## Antes de gerar

1. Confirme na documentação oficial da Meta o nome atual do endpoint, dos parâmetros e o preço. Os valores abaixo são de referência (dez/2026) e podem ter mudado.
2. Estime e mostre o custo: vídeo ≈ US$ 0,08 por segundo (30 s ≈ US$ 2,40 por tentativa); imagem ≈ US$ 0,01.
3. Espere o "sim" explícito da pessoa para aquele gasto.

## Prompt por cena

Use a tabela de cenas da skill `roteiro-curta-animado`: ação, câmera, luz, personagem (frase-âncora), duração.
Peça 9:16 para Reels e Stories ou 4:5 para feed. Uma cena por chamada.

## Depois de gerar

Salvar em `operacoes/<ativa>/criativos/videos/ia/`, montar com `python scripts/video_pipeline.py montar` e exportar com `exportar`.
Rotular como conteúdo de IA quando a Meta exigir.

## Limites

Nada de pessoa real, de cliente ou de depoimento gerado. Sem chave, a skill para e explica como a pessoa cria a conta.
