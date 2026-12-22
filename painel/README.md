# Painéis

- `dashboard.py`: painel Streamlit, para explorar os dados.
  `streamlit run painel/dashboard.py` (da raiz do repositório).
- `gerar_dados_html.py`: gera `docs/dados.json` para o painel em HTML (`docs/index.html`).
- `analise.py`: as contas usadas pelos dois painéis (série diária com zeros, dias atípicos por
  Poisson, perfil sazonal, Mann-Kendall com correção de empates, Theil-Sen, Mann-Kendall sazonal,
  taxas por 100 mil).
- `teste_painel.py`: confere as contas contra o relatório final e abre o painel Streamlit sem
  navegador. `python painel/teste_painel.py`.

Abas do Streamlit: Visão geral, Calendário, Sazonalidade, Tendências, Taxas por idade (liberada
com `dados/corrigida/internacoes_diario.csv` e `dados/populacao_botucatu.csv`, colunas
`ano;faixa;populacao`, faixa = `menor5`, `5a64`, `65mais` ou `total`) e Dados e método.
