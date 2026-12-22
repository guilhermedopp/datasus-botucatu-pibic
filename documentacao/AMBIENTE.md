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
| Apache ECharts (página, hospedado em `docs/assets/vendor/`) | 5.5.1 |
| Fontes da página | Inter 5.3.2 e Spectral 5.3.1 (`@fontsource`) |
| Conferência independente | scipy 1.18.1, pymannkendall 1.4.3 (não usados pelo pipeline) |
| Teste da página | Node 22, jsdom 24, echarts 5.5.1 |

As versões do extrator na máquina da coleta (pyreaddbc, dbfread, pyarrow) não foram registradas pela
coleta de referência; a próxima coleta deve rodar `pip freeze > documentacao/ambiente_coleta.txt`.

`requirements.txt` lista as bibliotecas sem versão fixa. Para reproduzir exatamente, use as versões
desta tabela.
