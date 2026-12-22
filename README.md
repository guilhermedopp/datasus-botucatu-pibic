# datasus-botucatu-pibic

Internações hospitalares pelo SUS (SIH/DATASUS, arquivos RD de SP) de residentes de
**Botucatu/SP** (código IBGE 350750), 2015–2025, em três grupos de doença, pelo diagnóstico
principal (`DIAG_PRINC`) e pela data de internação (`DT_INTER`). Projeto PIBIC/CNPq no INPE.

| Grupo | CID-10 |
|---|---|
| Respiratórias | J00–J99 |
| Cardiovasculares | I00–I99 |
| Diarreicas e infecciosas intestinais | A00–A09 |

## Estrutura

```
extrator/       extrator.py (baixa os RD do FTP do DATASUS e gera a série diária), comum.py, teste_extrator.py
dados/
  original/     botucatu_ANO.csv do extrator antigo (usados no relatório final)
  corrigida/    saída do extrator novo (vazia até rodar o extrator)
painel/         painel Streamlit, gerador do JSON do painel em HTML, contas (analise.py) e testes
docs/           painel em HTML para o GitHub Pages (index.html + dados.json)
materiais/      relatório parcial, modelo do JHI e outros materiais
```

## Como rodar

```
pip install -r requirements.txt
python extrator/extrator.py          # baixa ~140 arquivos RD de SP (alguns GB) e grava dados/corrigida/
python painel/gerar_dados_html.py    # atualiza docs/dados.json
streamlit run painel/dashboard.py    # painel Streamlit
python -m http.server -d docs 8000   # painel em HTML em http://localhost:8000
```

Testes: `python extrator/teste_extrator.py` e `python painel/teste_painel.py`.

## Série original e série corrigida

- **Original** (`dados/original/`): extrator antigo, que lia só os 12 arquivos RD do próprio ano.
  Como o RD é organizado por mês de processamento, ficam de fora as internações do fim de cada ano
  faturadas em jan–mar seguintes (nenhum registro depois de 29/12). Não filtrava AIH de longa
  permanência nem AIH repetida. São os números da Tabela 1 do relatório final.
- **Corrigida** (`dados/corrigida/`): extrator novo, que lê as competências até 12 meses depois do
  período, tira AIH de longa permanência (`IDENT = 5`) e repetidas (mesmo `N_AIH`), preenche com
  zero os dias sem internação, separa por faixa etária e para com erro se faltar um arquivo.

Os CSVs anuais não trazem os dias sem internação; todas as contas dos painéis os preenchem com zero.

## Painel em HTML (GitHub Pages)

`docs/index.html` lê `docs/dados.json`, gerado pelo `painel/gerar_dados_html.py`; a página só
desenha. Para publicar: Settings → Pages → Build and deployment → Source: *Deploy from a branch*,
Branch: `main`, pasta `/docs`. O endereço fica `https://guilhermedopp.github.io/datasus-botucatu-pibic/`.

## Observações

- Os totais podem diferir do TabNet, que agrega os CIDs em grupos diferentes; a comparação ainda
  não foi validada.
- Dados agregados por dia, sem identificação de pacientes. Os registros individuais que o extrator
  grava ficam em `dados_brutos/`, fora do git.
