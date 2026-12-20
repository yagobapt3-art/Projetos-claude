# Conectores (MCP) da agência

| Conector | Para quê | Situação em 20/12/2026 | Como ligar | Custo |
|---|---|---|---|---|
| Meta Ads (oficial) | ler campanhas, criar pausado, públicos | Configurado em `.mcp.json`; falta o seu login | No Claude Code, dentro da pasta: `/mcp` → `meta-ads` → Authenticate → login com Facebook. Alternativa: claude.ai → Configurações → Conectores → Adicionar conector personalizado → `https://mcp.facebook.com/ads` | Grátis. Beta: nem toda conta de anúncios foi liberada |
| Lovable (oficial) | criar e editar páginas | Conectado e testado em 20/12/2026 (leitura do perfil e da área de trabalho, sem gastar crédito). O projeto "Bibliotecaneurofuncional" está lá | Nada a fazer; aparece no Claude Code quando você usa a mesma conta | Grátis para conectar; criar e editar gasta créditos do seu plano Lovable |
| ElevenLabs (oficial) | voz, música, efeitos, imagem e vídeo | Conectado e testado em 20/12/2026 (consulta de uso, sem gastar crédito). Plano gratuito: 10.000 caracteres por mês | Nada a fazer; cada geração gasta créditos | Pago por uso (plano gratuito limitado) |

Fonte do endereço da Meta: documentação oficial, https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-get-started

Sem o conector da Meta, a análise de campanha funciona com o CSV exportado do Gerenciador
(`campanhas/dados/`) e `scripts/lucro.py`.

## O que nenhum conector faz

- Subir vídeo ou imagem do computador para o Gerenciador (manual).
- ZapData e Zuptos: sem integração pública; use os relatórios exportados.
