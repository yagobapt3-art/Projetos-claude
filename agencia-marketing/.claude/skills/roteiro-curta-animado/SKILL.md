---
name: roteiro-curta-animado
description: "Roteirizar curtas animados e cenas ilustrativas para anúncios (15 a 60 s) com bíblia de personagens, cena a cena com duração, câmera, luz, som, texto na tela e prompt de geração por cena. Use quando a pessoa pedir curta animado, animação, vídeo ilustrado, cenas geradas por IA, storyboard ou prompt de vídeo por cena."
---

# Roteiro de curta animado

Saída: `operacoes/<ativa>/criativos/briefs/curta-<nome>.md`. Formato padrão das cenas segue o modelo da pessoa, se existir em `docs/modelo-curta.md` (o modelo original dela não foi recuperado; peça para ela colar quando quiser).

## Bíblia de personagens (antes das cenas)

| Personagem | Idade e aparência | Roupa fixa | Personalidade | Frase-âncora para o prompt |
|---|---|---|---|---|

A frase-âncora se repete igual em todo prompt para manter consistência (ou use `varg-consistent-characters`).

## Cenas

| # | Duração | Câmera | Ação | Luz e cor | Som e fala | Texto na tela | Prompt de geração |
|---|---|---|---|---|---|---|---|

Regras: gancho visual em até 2 s; uma ideia por cena; 3 a 5 s por cena; CTA final com 3 s.

## Produção

- Local e grátis: cenas como imagem + `python scripts/video_pipeline.py montar roteiro.yaml` (animatic), ou animação tipográfica com a skill `hyperframes`.
- Por IA, pago: `muse-video-meta`, `varg-ai` ou `ai-ugc-ad-video`. Some o custo de todas as cenas e peça "sim" antes.
- Narração: `text-to-speech` (pago) ou gravada pela pessoa.

## Limites

Personagem de IA não é cliente nem dá depoimento. Rotular conteúdo gerado por IA quando a Meta exigir.
