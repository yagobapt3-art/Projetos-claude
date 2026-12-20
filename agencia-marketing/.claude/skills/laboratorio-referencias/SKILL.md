---
name: laboratorio-referencias
description: "Laboratório de análise e combinação de referências de anúncios. Use quando a pessoa mandar vídeos, imagens, prints ou áudios de anúncios (de concorrentes ou próprios), pedir para analisar, dissecar, desmontar ou entender um criativo, identificar gancho, copy, CTA, cortes, ritmo e animações, transcrever falas, extrair cenas, ou combinar várias referências num conceito novo."
---

# Laboratório de referências

Trabalha só na operação ativa (`python scripts/operacao.py atual`). Todo arquivo fica em `operacoes/<ativa>/referencias/`.

## 1. Receber

Para cada arquivo recebido (vídeo, imagem, áudio):
```
python scripts/laboratorio.py importar <arquivos> --origem concorrente|proprio|inspiracao --marca "Nome" [--link URL]
```
Link de anúncio da Biblioteca de Anúncios: guarde em `--link`. Baixar o vídeo do link é com a pessoa ou com a skill `ad-library-teardown` (paga). Nunca baixe de site que proíbe.

## 2. Medir (automático, grátis, local)

```
python scripts/laboratorio.py analisar <id>      # ou: analisar todos
```
Gera em `referencias/analises/<id>/`: `analise.json` (fatos), `analise.md`, `storyboard.jpg` e `quadros/`.
Fatos medidos: duração, formato, cortes e cortes por minuto, plano médio, transcrição com tempo de cada palavra,
fala dos 3 primeiros segundos, texto na tela (OCR), palavras por minuto, paleta de cor (imagem).
`--modelo medium` transcreve melhor (mais lento). `--sem-transcricao` pula a fala.

## 3. Ler o criativo (o seu trabalho de julgamento)

Abra `analise.md`, olhe `storyboard.jpg` e os quadros, e preencha a tabela "Leitura do criativo":
gancho (0 a 3 s), promessa, mecanismo ou prova, oferta e preço, CTA, estrutura (sequência de blocos),
cortes e ritmo, animações, textos e efeitos, formato. Toda afirmação aponta a evidência (segundo ou trecho).
Depois escreva "Por que provavelmente funciona", "O que modelar (estrutura, não texto)" e os riscos.
Escala na Biblioteca de Anúncios (3+ anúncios com a mesma peça) indica tração, não lucro. Diga isso.

## 4. Combinar

```
python scripts/laboratorio.py combinar <id1> <id2> [...] --nome "nome-do-conceito"
```
Gera `referencias/combinacoes/<nome>.md`. Preencha de onde vem cada elemento e como ele se adapta à oferta da operação,
usando `marca/tom-de-marca.md` e `publico/publico.md`. O conceito vai para o diretor-criativo virar brief em `criativos/briefs/`.

## Limites

- Modelar estrutura, nunca copiar texto, imagem, marca, música ou pessoa.
- Nada de depoimento inventado na adaptação.
- OCR erra em fonte estilizada e a transcrição erra nome próprio: confira antes de citar.
