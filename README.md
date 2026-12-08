# Bíblia do dia

Um trecho da Bíblia por dia — Salmos, Provérbios, Evangelhos, Epístolas e outros
livros — exibido a partir de um **PDF local da Bíblia** (`~/Downloads/Biblia.pdf`),
sem publicar o PDF e sem reproduzir as notas de estudo da edição.

🌐 **Site:** https://plabiany-ops.github.io/biblia-do-dia/

## Como funciona

O GitHub Pages é só site estático: ele não roda Python nem lê PDF. Por isso o
trabalho é dividido em duas partes:

1. **Extração (uma vez, na sua máquina):** `scripts/extrair_biblia.py` converte o
   PDF com `pdftohtml -xml` (poppler) e separa o texto pelo **tamanho da fonte**:
   versículos (≥16) de notas de rodapé (12) e marcadores de nota (9). O resultado
   é `data/versiculos-do-dia.json` — 465 trechos curados (um por salmo, trechos
   famosos obrigatórios e amostras dos demais livros), extraídos de
   31.098 versículos.
2. **Exibição diária (no navegador):** `assets/js/main.js` combina a data de hoje
   (fuso `America/Campo_Grande`) com o índice do arquivo e mostra exatamente um
   trecho — o mesmo para todos os visitantes, sem repetir até o ciclo de 465 dias
   acabar. Dá para reler dias anteriores (`#d=AAAA-MM-DD` ou os cartões da página),
   copiar, compartilhar no WhatsApp e sortear outro trecho.

## Conteúdo

- `index.html` — página única do site
- `assets/css/style.css` / `assets/js/main.js` — estilos e a lógica diária, sem dependências externas
- `data/versiculos-do-dia.json` — trechos gerados (fonte do site)
- `scripts/extrair_biblia.py` — extrator do PDF (só biblioteca padrão + `pdftohtml`)
- `Biblia.pdf` **não** está no repositório (está no `.gitignore`); ele continua só em `~/Downloads/`

## Como regerar os dados

```bash
# requer apenas python3 (biblioteca padrão) e pdftohtml/poppler, já instalados
python3 scripts/extrair_biblia.py
# com os versículos em inglês (campo textoEn) a partir do USFX da WEB:
python3 scripts/extrair_biblia.py --ingles /caminho/engwebu_usfx.xml
# outro PDF/edição:
python3 scripts/extrair_biblia.py --pdf /caminho/outra-biblia.pdf
```

O USFX da World English Bible Updated (domínio público) pode ser baixado de
`https://ebible.org/Scriptures/engwebu_usfx.zip` — ele fica só na máquina,
como o PDF em português; o site usa apenas o campo `textoEn` já embutido no JSON.

O script imprime os avisos do parser (hoje são 10, de 6 linhas problemáticas em
144 mil — versículos com letras espaçadas na diagramação, que ficam fora dos
trechos gerados). Se uma referência obrigatória não for extraída, ele para com
erro em vez de gerar dados errados.

## Temas de cor e idioma

Os botões no topo da página trocam o tema (Padrão, Preto, Verde, Azul) e o idioma
(**EN** / **PT**). A escolha fica salva no navegador (`localStorage`). No modo
English, menus, datas, referências **e os versículos** são mostrados em inglês
(World English Bible, domínio público); no modo português, os versículos são
Almeida, conforme o PDF local.

## Como visualizar localmente

```bash
python3 -m http.server 8000
# acesse http://localhost:8000
```

## Fonte e direitos

Texto: **Almeida Revista e Corrigida** (edição Revista e Corrigida de 1914,
revisão de 2015, conforme o PDF local). As notas de estudo, referências cruzadas
e auxílios editoriais dessa edição **não** são reproduzidos — somente o texto dos
versículos. Os trechos em inglês usam a **World English Bible Updated**
(domínio público, via eBible.org).

No mesmo padrão do site irmão
[olho-de-ra-wvc-2018](https://plabiany-ops.github.io/olho-de-ra-wvc-2018/):
página única, sem dependências externas, publicada pelo GitHub Pages a partir
da branch `main`.
