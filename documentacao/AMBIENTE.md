# Ambiente e versões

Registro da versão de referência (22/12/2026).

| Item | Versão |
|---|---|
| Commit de referência antes da revisão | `898008d` (ver `validacao/referencia_898008d.json`) |
| Versão dos dados | `coleta-2026-12-22` (coleta em 22/12/2026, arquivos RD até a competência 2026-10) |
| Período analisado | 01/01/2015 a 31/12/2025 |
| Python (análise e geração do painel) | 3.13 |
| pandas | 3.0.5 |
| numpy | 2.5.3 |
| pyreaddbc, dbfread, pyarrow (extrator) | 2.0.4, 2.0.7, 27.0.0 |
| Apache ECharts (página, hospedado em `docs/assets/vendor/`) | 5.5.1 |
| Fontes da página | Inter 5.3.2 e Spectral 5.3.1 (`@fontsource`) |
| Testes | pytest 9.2.0 |
| Conferência independente | scipy 1.18.1, pymannkendall 1.4.3 (não usados pelo pipeline) |
| Painel antigo em Streamlit (opcional) | streamlit 1.59.1, plotly 7.2.0 |
| Teste da página | Node 22, jsdom 24, echarts 5.5.1 |

A coleta de referência (22/12/2026, 00:00) não registrou as versões das bibliotecas do extrator. As da tabela
são as da segunda coleta, feita no mesmo dia pelo GitHub Actions (execução 51114947617, Python 3.13.18, com
pandas 3.1.2 e numpy 2.5.5), que leu os mesmos 142 arquivos e chegou aos mesmos totais por grupo e ano.

`requirements.txt` fixa as versões desta tabela. Com elas, instaladas num ambiente limpo com Python 3.13, os
testes passam e `docs/dados.json` e os CSV saem idênticos aos publicados.
