# Painel de internações — Botucatu/SP (SIH/DATASUS, 2015–2025)

Versão do `dashboard.py` do repositório organizada em abas, no escopo da pesquisa inicial
(só internações; sem clima nem queimadas).

## Rodar

```
pip install -r ../requirements.txt
python teste_painel.py        # confere as contas e abre o painel sem navegador
streamlit run dashboard.py    # abre no navegador
```

Funciona de qualquer pasta: os dados ficam em `dados/`, ao lado do `dashboard.py`.

## Abas

- **Calendário:** os calendários anuais, o detalhe do dia e a linha do mês do painel
  original. Agora os dias sem internação entram como zero, e o dia atípico (✕) é o que passa
  do limiar de Poisson com a média diária do mesmo mês e ano (probabilidade ≤ 1%). A regra
  antiga (média + 2 desvios dos dias com internação) não funcionava para as diarreicas.
- **Sazonalidade:** média diária por mês contando os zeros, faixa entre o menor e o maior ano,
  mapa ano × mês e comparação com o cálculo do relatório (sem zeros).
- **Tendências:** totais anuais com Mann-Kendall e reta de Theil-Sen (os mesmos números do
  relatório na série original), Mann-Kendall sazonal nos totais mensais e opção de tirar
  2020–2021.
- **Taxas por faixa etária:** por 100 mil habitantes, com Mann-Kendall em cada faixa. Fica
  bloqueada, explicando o que falta, até existirem `dados/corrigida/internacoes_diario.csv`
  (extrator novo) e `dados/populacao_botucatu.csv` (colunas `ano;faixa;populacao`, faixa =
  `menor5`, `5a64`, `65mais` ou `total`; estimativas do DATASUS/IBGE).
- **Sobre os dados:** fonte, recortes e resumo da série.

## Dados

- Série original: os `botucatu_ANO.csv` ao lado do `dashboard.py` (ou em `dados/original/`), gerados pelo extrator antigo, com o corte de dezembro.
- `dados/corrigida/`: vazio até você rodar o extrator novo (ver `LEIA-ME.md` lá dentro).
  Com arquivos lá, aparece na barra lateral a opção de trocar de série.

`analise.py` tem as contas (zeros, Poisson, perfil sazonal, Mann-Kendall, Theil-Sen, taxas)
separadas do Streamlit, para testar e reaproveitar no artigo.
