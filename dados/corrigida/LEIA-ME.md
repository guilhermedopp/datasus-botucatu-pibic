# Série corrigida

Fica vazia até rodar o extrator novo (`python extrator/extrator.py`), que grava aqui:

- `botucatu_2015.csv` … `botucatu_2025.csv`: mesmo formato da série original. Com eles, a opção
  "Corrigida" aparece no painel Streamlit e o `gerar_dados_html.py` passa a usar esta série.
- `internacoes_diario.csv`: série diária com idade; libera as taxas por faixa etária (junto com
  `dados/populacao_botucatu.csv`).
- `internacoes_resumo_anual.csv` e `internacoes_coleta.json`: conferência e data da coleta.
