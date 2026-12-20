# Como usar a agência

## 1. Instalar no Windows (uma vez)

1. Baixe esta pasta: no GitHub, abra o repositório `Projetos-claude`, escolha a branch `claude/eager-gauss-wlyn9d`,
   clique em **Code → Download ZIP** e extraia. Ou, com Git: `git clone -b claude/eager-gauss-wlyn9d <endereço do repositório>`.
2. Abra o PowerShell **dentro da pasta `agencia-marketing`** e rode:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\instalar-windows.ps1
   ```
   Ele instala Python 3.12, Node.js, Git, FFmpeg, Tesseract (com português), Claude Code, HyperFrames,
   as bibliotecas Python e o modelo do Whisper. No fim, roda os testes. Se ele pedir para fechar e abrir o PowerShell,
   faça isso e rode de novo.
3. Na mesma pasta, rode `claude`, faça login e **aceite a pergunta "Do you trust the files in this folder?"**.
   Sem isso, o Claude Code ignora as permissões da agência e vai perguntar tudo.
4. Dentro do Claude Code: `/mcp` → `meta-ads` → **Authenticate** → login com o Facebook (conector oficial, em beta).
5. Chaves de serviços pagos (só os que for usar): abra o `.env` com o Bloco de Notas e preencha. Nunca cole chave na conversa.

## 2. Usar no dia a dia

Abra o PowerShell na pasta e rode `claude`. Fale normalmente ou use os comandos:

| Comando | O que faz |
|---|---|
| `/status` | operação ativa, ofertas e próximos passos |
| `/operacao <nome>` | trocar de operação ou criar uma nova |
| `/nova-oferta` | abrir uma oferta dentro da operação |
| `/minerar` | minerar ofertas e anúncios escalados |
| `/referencias` | importar e analisar vídeos e prints de concorrentes |
| `/modelar` | engenharia reversa e modelagem de oferta |
| `/copy` | anúncios, ganchos, roteiros UGC e WhatsApp |
| `/criativos` | conceitos e estáticos 4:5, 1:1 e 9:16 |
| `/video` | editar, legendar, formatos e exportar para a Meta |
| `/curta-animado` | roteiro e cenas de curta animado |
| `/pagina` | página de vendas (Lovable) e checagem |
| `/revisar` | revisão de copy e compliance |
| `/analisar-campanha` | lucro, CPA e ROAS com imposto de 13,85% |
| `/ferramentas` | o que está instalado e o que falta |

Exemplos em linguagem natural: "Na Biblioteca, analisa esse vídeo de concorrente: C:\Users\...\video.mp4",
"Quanto posso pagar por venda num produto de R$ 27?", "Cria uma operação nova chamada Studio Pet".

## 3. Operações separadas

Cada operação tem a própria pasta em `operacoes/<nome>/`: marca, público, concorrentes, referências, criativos,
páginas, campanhas, histórico e resultados. Só a operação ativa pode receber arquivos (um bloqueio automático
impede misturar). Para conferir: `.venv\Scripts\python scripts\operacao.py verificar`.

## 4. O que é grátis e o que gasta dinheiro

| Tipo | Ferramentas | Custo |
|---|---|---|
| Edição local | FFmpeg, Whisper, Tesseract, Pillow, HyperFrames, scripts da agência | Grátis, roda no seu PC |
| Conectores | Meta Ads (leitura e criação pausada), Lovable | Conectar é grátis; o Lovable gasta créditos ao criar e editar |
| Geração por IA | ElevenLabs (voz, música, efeitos), varg (vídeo e imagem por IA), Muse da Meta, HeyGen, OpenRouter | Pago por uso; o Claude sempre mostra o custo e espera o seu "sim" |
| Mineração | ScrapeCreators, Apify | Pago por uso; sem eles, use a Biblioteca de Anúncios da Meta manualmente |

## 5. Se algo der errado

- `.venv\Scripts\python scripts\checar_ambiente.py` mostra o que falta e como corrigir.
- `.venv\Scripts\python tests\testar_tudo.py` testa a agência inteira numa operação temporária e não mexe nas suas.
