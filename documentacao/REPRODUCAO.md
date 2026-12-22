# Como reproduzir

## Ambiente

Python 3.11 ou mais novo. Versões usadas na versão de referência em [AMBIENTE.md](AMBIENTE.md).

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Regerar o painel e as exportações a partir dos dados do repositório (sem baixar nada)

```
python extrator/versao_coleta.py       # só se internacoes_coleta.json mudar
python painel/gerar_fluxograma.py      # fluxograma em SVG
python painel/gerar_dados_html.py      # docs/dados.json e docs/exportacoes/
python -m http.server -d docs 8000     # painel em http://localhost:8000
```

A geração é determinística: com os mesmos dados, `dados.json` e os CSVs saem idênticos byte a byte
(conferido por `testes/teste_dados.py`).

## Testes

```
python -m pytest                       # testes/ e extrator/
python extrator/teste_extrator.py      # extrator com dados inventados
python testes/teste_dados.py           # totais de referência, agregações, estatísticas, JSON, CSV
python painel/teste_painel.py          # funções e painel Streamlit (precisa de streamlit)
```

Teste da página sem navegador (opcional; precisa de Node 18+). Abre as cinco abas, usa filtros,
calendário, ampliação e exportação, e confere as contas da página contra as exportações do Python:

```
npm install --prefix /tmp/ferramentas jsdom@24 echarts@5.5.1
NODE_PATH=/tmp/ferramentas/node_modules node testes/teste_pagina.js
```

Com temperatura inventada, para testar a aba de ondas de calor (não grave em dados/clima/):

```
python testes/clima_sintetico.py /tmp/raiz_sintetica
python painel/gerar_dados_html.py --raiz /tmp/raiz_sintetica --saida /tmp/raiz_sintetica/dados.json --exportacoes /tmp/raiz_sintetica/exp
DADOS_SINTETICOS=/tmp/raiz_sintetica/dados.json NODE_PATH=/tmp/ferramentas/node_modules node testes/teste_pagina.js
```

## Ondas de calor (temperatura do INMET)

```
python clima/baixar_inmet.py           # ou: --bdmep arquivo.csv
python painel/gerar_dados_html.py
```

Detalhes, escolha da estação e normal climatológica em [clima/LEIA-ME.md](../clima/LEIA-ME.md).

Contraste das cores do painel (WCAG):

```
python validacao/contraste.py
```

Conferência independente das estatísticas complementares (opcional):

```
pip install scipy pymannkendall
python validacao/conferencia_independente.py
```

## Nova coleta do DATASUS

```
python extrator/extrator.py                       # baixa ~150 arquivos RD de SP (vários GB)
python extrator/versao_coleta.py
python painel/gerar_dados_html.py
python -m pytest
```

Uma nova coleta muda os números de referência dos testes (`testes/teste_dados.py`) quando há registros
novos. Isso não é erro a esconder: investigue a diferença, registre-a no `CHANGELOG.md` e só então
atualize os valores de referência.
