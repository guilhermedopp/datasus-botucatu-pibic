# Painéis

- `analise.py`: as contas (série diária com zeros, dias com contagem elevada por Poisson, perfil
  sazonal, Mann-Kendall com correção de empates, Theil-Sen, Mann-Kendall sazonal, taxas por 100 mil) e,
  separadas, as análises complementares (autocorrelação, Mann-Kendall sazonal com dependência,
  intervalos de Sen, Holm, comparação entre séries).
- `gerar_dados_html.py`: gera `docs/dados.json` e `docs/exportacoes/` para o painel em HTML. Determinístico.
- `gerar_fluxograma.py`: gera `docs/assets/fluxograma_pipeline.svg`.
- `dashboard.py`: painel Streamlit, para explorar os dados. `streamlit run painel/dashboard.py`.
- `teste_painel.py`: confere as contas contra o relatório final e abre o painel Streamlit sem
  navegador (precisa de streamlit).

Os testes dos dados, do JSON e das exportações estão em `testes/`.
