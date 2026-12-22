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

## O que tem

- **Cabeçalho e filtros numa linha:** doenças (botões), período (anos), "Sem 2020–21" e série
  original/corrigida. Valem para todas as abas e empilham no celular.
- **Visão geral:** um cartão por doença com o total do período, a tendência (Theil-Sen e p do
  Mann-Kendall, colorida só quando p < 0,05) e uma minicurva dos totais mensais; gráfico mensal
  com zoom (barra deslizante e botões 1 ano / 3 anos / Tudo) e a faixa da COVID marcada; totais
  anuais com escala própria por doença.
- **Calendário:** um calendário por doença no ano escolhido, com zeros em cinza, dias atípicos
  (✕, limiar de Poisson com a média do mês, chance ≤ 1%) e a estação do ano. Clicar num dia mostra
  o detalhe e a linha do mês.
- **Sazonalidade:** média diária por mês contando os zeros, com a faixa entre o menor e o maior
  ano; mapa ano × mês; comparação com o cálculo do relatório (sem zeros).
- **Tendências:** totais anuais com a reta de Theil-Sen e tabela do Mann-Kendall anual e sazonal.
- **Taxas por idade:** por 100 mil habitantes, liberada quando existirem
  `dados/corrigida/internacoes_diario.csv` (extrator novo) e `dados/populacao_botucatu.csv`
  (`ano;faixa;populacao`, faixa = `menor5`, `5a64`, `65mais` ou `total`).
- **Dados e método:** tabela por dia, mês ou ano para baixar em CSV e o resumo do método.

Cores: azul (respiratórias), laranja (cardiovasculares) e verde-água (diarreicas), de uma paleta
testada para daltonismo, com tons próprios para o tema claro e o escuro do Streamlit.

## Dados

- Série original: os `botucatu_ANO.csv` ao lado do `dashboard.py` (ou em `dados/original/`), gerados pelo extrator antigo, com o corte de dezembro.
- `dados/corrigida/`: vazio até você rodar o extrator novo (ver `LEIA-ME.md` lá dentro).
  Com arquivos lá, aparece na barra lateral a opção de trocar de série.

`analise.py` tem as contas (zeros, Poisson, perfil sazonal, Mann-Kendall, Theil-Sen, taxas)
separadas do Streamlit, para testar e reaproveitar no artigo.
