---
name: fabrica-criativos
description: "Linha de produção de criativos da agência, do conceito ao arquivo pronto para subir na Meta. Use ao produzir ou editar anúncios estáticos ou em vídeo, legendar, reformatar (9:16, 4:5, 1:1), converter vídeo HDR do iPhone, montar animatic, criar animações e cenas, gerar imagem, voz ou vídeo por IA, ou exportar para Meta Ads. Separa o que é edição local grátis do que é geração por IA paga."
---

# Fábrica de criativos

Sempre na operação ativa. Saídas em `operacoes/<ativa>/criativos/`.

## As três camadas (diga sempre em qual está)

| Camada | Ferramentas | Custo |
|---|---|---|
| Edição local | `scripts/video_pipeline.py`, `scripts/criativo_estatico.py`, skill `ffmpeg-skill`, FFmpeg, faster-whisper, Tesseract | Grátis |
| Animação local | skill `hyperframes` e `hyperframes-registry` (HTML → vídeo), Node 22 | Grátis (HeyGen opcional é pago) |
| Geração por IA | skills `text-to-speech`, `voice-changer`, `dubbing`, `music`, `sound-effects` (ElevenLabs); `ai-ugc-ad-video`, `varg-consistent-characters`, `varg-ai` (varg); `muse-video-meta` (Meta) | Pago: mostrar custo e esperar "sim" |

## Fluxo

1. Brief: vem de `criativos/briefs/` (diretor-criativo) ou de uma combinação do laboratório.
2. Copy aprovada: `criativos/copies/`, já revisada pelo revisor-copy e pelo revisor-compliance.
3. Estático: `python scripts/criativo_estatico.py --titulo ... --texto ... --cta ... [--imagem foto.jpg] --id L01-A`
   (lote: `--lote criativos/briefs/lote.yaml`). A skill `static-ad` define a matriz de variação; o ID entra no nome do anúncio.
4. Vídeo gravado:
   - iPhone HDR: `python scripts/video_pipeline.py hdr-sdr bruto.mov`
   - Legenda: `python scripts/video_pipeline.py legendar video.mp4 --palavras 3`
   - Formatos: `python scripts/video_pipeline.py formatos video.mp4 --formatos 9x16,4x5,1x1` (fundo desfocado, sem cortar)
   - Animações (preço, selo, CTA, lista): skill `hyperframes`, renderizado sobre o vídeo
5. Animatic ou curta a partir de cenas: `python scripts/video_pipeline.py montar roteiro.yaml`.
6. Exportar: `python scripts/video_pipeline.py exportar video.mp4` e conferir com `checar`.
7. Tudo que vai ao ar passa pelo revisor-compliance antes.

## Regras

- Nunca cortar a duração da gravação original da pessoa; corte só se ela pedir.
- Antes de qualquer chamada paga: estimar o custo, mostrar e esperar o "sim".
- IA pode demonstrar o produto ou serviço; não pode fingir ser cliente nem dar depoimento.
- Voz ou rosto de alguém real só com consentimento escrito.
- Subir vídeo novo no Gerenciador é manual (o conector da Meta não sobe arquivo).
