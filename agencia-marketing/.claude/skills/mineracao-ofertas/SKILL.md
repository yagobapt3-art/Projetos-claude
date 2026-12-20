---
name: mineracao-ofertas
description: "Minerar ofertas escaladas e oportunidades de nicho na Biblioteca de Anúncios da Meta, marketplaces (Hotmart, Kiwify, ClickBank) e buscas, em português e em mercados hispânicos. Use quando a pessoa pedir para minerar, achar ofertas que estão vendendo, ver o que está escalado, pesquisar concorrentes de um nicho ou procurar uma nova oferta low ticket."
---

# Mineração de ofertas

Saída: `operacoes/<ativa>/ofertas/<oferta>/01-mineracao/relatorio-oportunidades.md` (ou, sem oferta, `concorrentes/`).

## Caminhos (do grátis ao pago)

1. **Grátis, pelo navegador**: Biblioteca de Anúncios (`facebook.com/ads/library`), sem login, um nicho e um país por vez. Filtro: anúncios ativos, mídia de vídeo e imagem.
2. **Grátis, pela web**: WebSearch nos marketplaces (Hotmart, Kiwify, Eduzz; ClickBank e Digistore nos EUA), Reclame Aqui, YouTube.
3. **Pago (pedir "sim" antes)**: skill `ad-library-teardown` e `scrapecreators-api` (ScrapeCreators, por crédito) ou Apify (`APIFY_TOKEN`).

## Critérios de escala (anotar para cada anúncio)

- Mesma peça em 3 ou mais anúncios ativos (a Biblioteca mostra "X anúncios usam este criativo").
- Rodando há 30 dias ou mais.
- Várias variações do mesmo ângulo.
- Página com checkout de plataforma conhecida.
Escala indica tração, não lucro. Diga isso no relatório.

## Relatório

| Oferta | País | Link | Sinais de escala | Preço e formato | Ângulo principal | Nota 0–10 |
|---|---|---|---|---|---|---|

Depois da tabela: as 3 melhores oportunidades, por quê, e o risco de cada (política, saturação, ética).
Vídeos promissores vão para o laboratório: `python scripts/laboratorio.py importar ... --origem concorrente --link URL`.

## Limites

Nunca entrar em conta de terceiros, nem raspar site que proíbe. Nome de pessoa que comentou não vai para relatório.
