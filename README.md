# Comparador de Preços — Web Scraper

Busca um produto em várias lojas, compara os preços e gera relatório
em JSON + Excel formatado. Construído para não quebrar quando um
site cai, muda de layout ou bloqueia a requisição.

## Instalação

```bash
pip install -r requirements.txt
cp .env.example .env
```

Abra o `.env` e ajuste se quiser (os valores padrão já funcionam).

## Como usar (único arquivo que você edita)

Abra **`config.py`** e mude apenas isto:

```python
PRODUTO = "RTX 4060"
CATEGORIA = "Placas de Vídeo"
PRECO_MAXIMO = 2500.00
```

Depois rode:

```bash
python main.py
```

Os relatórios saem na pasta `saida/`:
- `resultados.json` — dados limpos, prontos pra integrar em outro sistema
- `relatorio_precos.xlsx` — relatório visual, com a loja mais barata
  destacada em verde e preços acima do seu orçamento em vermelho

## Testar sem internet (modo mock)

Útil para conferir se o pipeline inteiro funciona antes de depender
dos sites reais, ou quando estiver sem conexão:

```
# no .env
USE_MOCK_DATA=true
```

Isso gera dados simulados realistas, sem fazer nenhuma requisição.

## Por que não vai "quebrar do nada"

- **Toda loja é isolada**: se uma falhar, as outras continuam normalmente.
- **Retry com backoff**: timeout ou erro de conexão tenta de novo
  automaticamente antes de desistir (configurável no `.env`).
- **Seletores com fallback**: cada dado (nome, preço) tenta várias
  formas de encontrar a informação no HTML antes de declarar erro —
  então uma mudança pequena no site não derruba o scraper.
- **User-Agent rotativo**: cada requisição finge ser um navegador
  diferente (Chrome, Firefox, Safari, Edge), reduzindo bloqueio por bot.
- **Tudo vai pro log** (`scraper.log`): se algo falhar de verdade, você
  vê exatamente qual loja, qual URL e qual foi o motivo — sem precisar
  adivinhar ou ficar com a tela travada esperando.

## Se um site mudar o layout (vai acontecer, é normal)

Abra `stores.py`, encontre a lista `SELECTORS_<LOJA>_NOME` ou
`SELECTORS_<LOJA>_PRECO`, abra o site no navegador, clique com botão
direito no preço → "Inspecionar" → copie a classe/seletor novo e
adicione no início da lista. O resto do código não precisa mudar.

## Estrutura do projeto

```
price_scraper/
├── config.py              ← você só edita este (busca/preço/lojas)
├── main.py                  ponto de entrada (python main.py)
├── stores.py                 scraper de cada loja
├── report_generator.py       gera o JSON e o Excel
├── utils.py                  logging, retry, rotação de User-Agent
├── requirements.txt
├── .env.example               copie para .env
└── .gitignore
```
