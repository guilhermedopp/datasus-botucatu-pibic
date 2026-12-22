# datasus-botucatu-pibic

Internações hospitalares diárias (SIH/SUS, arquivos RD) de residentes de **Botucatu/SP** (código IBGE 350750), 2015–2025, agrupadas por doença. Projeto PIBIC/INPE.

| Grupo | CID-10 |
|---|---|
| Diarreicas e infecciosas intestinais | A00–A09 |
| Cardiovasculares | I00–I99 |
| Respiratórias | J00–J99 |

## Estrutura
- `extrator.py` – baixa os `RDSP{AA}{MM}.dbc` do FTP do DATASUS e gera o CSV do ano.
- `data/botucatu_{ANO}.csv` – contagem por dia e grupo (`;`, UTF-8 com BOM). Dias sem internação não aparecem (= 0).
- `dashboard/index.html` – calendário interativo (abra no navegador; dados embutidos).
- `dados_botucatu/dashboard.py` – painel Streamlit em abas (calendário, sazonalidade, tendências com Mann-Kendall e Theil-Sen, taxas por faixa etária). Rode com `streamlit run dados_botucatu/dashboard.py`; detalhes em `dados_botucatu/README_painel.md`.
- `requirements.txt`

## Uso
```
pip install -r requirements.txt
python extrator.py 2015
```
Se o FTP der timeout, baixe o `.dbc` em https://datasus.saude.gov.br/transferencia-de-arquivos/ e coloque em `temp_dbc/`.

## Observações
- Usa o diagnóstico principal (`DIAG_PRINC`) e a data de internação (`DT_INTER`), só do ano pesquisado.
- Os totais podem diferir do TabNet, que agrega os CIDs em grupos diferentes; a comparação ainda não foi validada.
- Dados agregados, sem identificação de pacientes.
