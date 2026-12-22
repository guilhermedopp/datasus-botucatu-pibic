# Dicionário de dados

## `dados/original/botucatu_AAAA.csv` e `dados/corrigida/botucatu_AAAA.csv`

Separador `;`, UTF-8 com BOM. Só dias com pelo menos uma internação no grupo.

| Coluna | Tipo | Descrição |
|---|---|---|
| `DATA_EXATA` | data (AAAA-MM-DD) | data de internação (`DT_INTER`) |
| `GRUPO_DOENCA` | texto | `Respiratórias (J00-J99)`, `Cardiovasculares (I00-I99)` ou `Diarreicas e Infecciosas Intestinais (A00-A09)` |
| `Total_Internacoes_Dia` | inteiro ≥ 1 | internações (AIH) de residentes de Botucatu nesse dia e grupo |

## `dados/corrigida/internacoes_diario.csv`

Separador `,`. Uma linha por dia de 2015-01-01 a 2025-12-31 (4.018 dias), com zeros. Só o total de
cada grupo: a faixa etária e o subgrupo diários não são publicados, porque têm muitas células de 1 ou 2
internações (ver `internacoes_mensal_detalhado.csv`).

| Coluna | Descrição |
|---|---|
| `data` | data de internação |
| `<g>_total` | internações do grupo `g` (`resp`, `cardio`, `diarreicas`) |

## `dados/corrigida/internacoes_mensal_detalhado.csv`

Separador `,`. Uma linha por mês de 2015-01 a 2025-12 (132 meses), com zeros.

| Coluna | Descrição |
|---|---|
| `mes` | mês de internação (AAAA-MM) |
| `<g>_total` | internações do grupo `g` |
| `<g>_menor5`, `<g>_5a64`, `<g>_65mais` | por faixa etária (anos completos, a partir de `IDADE` e `COD_IDADE`) |
| `<g>_idade_ign` | idade inválida ou ausente |
| `resp_iras_superiores` (J00–J06), `resp_influenza_pneumonia` (J09–J18), `resp_outras_iras_inferiores` (J20–J22), `resp_cronicas_inferiores` (J40–J47) | subgrupos respiratórios |
| `cardio_hipertensivas` (I10–I15), `cardio_isquemicas` (I20–I25), `cardio_insuf_cardiaca` (I50), `cardio_cerebrovasculares` (I60–I69) | subgrupos cardiovasculares |

A versão diária com faixa e subgrupo é gravada pelo extrator em `dados_brutos/internacoes_diario_detalhado.csv`,
fora do git, para uso local.

## `dados/corrigida/internacoes_resumo_anual.csv`

Totais anuais por grupo (`<g>_total`), total do relatório final (`<g>_relatorio`, = série original),
diferença e total de dezembro.

## `dados/corrigida/internacoes_defasagem.csv`

Separador `,`. Mede o atraso de processamento. Só as combinações com pelo menos uma internação.

| Coluna | Descrição |
|---|---|
| `grupo` | `resp`, `cardio` ou `diarreicas` |
| `ano_internacao` | ano da data de internação |
| `meses_defasagem` | meses entre o mês da internação e a competência do arquivo RD (0 = mesmo mês) |
| `internacoes` | número de internações |

## `dados/corrigida/internacoes_coleta.json` e `coleta_versao.json`

Registro da coleta: data, fonte, arquivos RD lidos (tamanho; a partir desta versão do extrator também
competência e SHA-256), arquivos ausentes, cobertura da janela posterior de cada ano e registros em cada
etapa da limpeza. `coleta_versao.json` identifica a versão congelada (`coleta-2026-12-22`) e traz o
SHA-256 dos arquivos de dados do repositório.

## `dados/populacao/`

| Arquivo | Colunas |
|---|---|
| `populacao_ibge.csv` | `ano, populacao, fonte` (IBGE; 2023 é a média de 2022 e 2024) |
| `taxas_por_100mil.csv` | `ano, respiratorias, cardiovasculares, diarreicas` (internações por 100 mil habitantes, taxa bruta) |

`validacao/comparacao_tabnet.csv`: `grupo, ano, tabnet, pipeline, diferenca`.

## `docs/exportacoes/`

CSV com separador vírgula, decimal ponto, UTF-8. Só a série do extrator corrigido; a do relatório final
aparece apenas em `comparacao_extratores.csv`.

| Arquivo | Colunas |
|---|---|
| `internacoes_diarias.csv` | `data, respiratorias, cardiovasculares, diarreicas` |
| `internacoes_mensais.csv` | `mes (AAAA-MM), …` |
| `internacoes_anuais.csv` | `ano, …` |
| `sazonalidade.csv` | `cenario, grupo, estacao, media_internacoes_dia, min_media_anual, ano_min, max_media_anual, ano_max, media_so_dias_com_internacao` (internações por dia; estações do hemisfério Sul: verão 21/12–19/03, outono 20/03–20/06, inverno 21/06–21/09, primavera 22/09–20/12; o verão de cada ano civil reúne 01/01–19/03 e 21/12–31/12) |
| `estatisticas.csv` | `cenario, periodo, grupo, teste, tipo (principal / relatório final), n, S, tau, z, p, p_holm, theil_sen, ic95_inf, ic95_sup, unidade_inclinacao` |
| `comparacao_extratores.csv` | `grupo, ano, mes, original, corrigida, diferenca` |
| `metadados.json` | versão, data da coleta, fonte, unidade, descrição dos arquivos |
| `temperatura_ondas_calor_diaria.csv` | `data, tmax, tmax_media_mes, limiar, diferenca_da_media, dia_quente (0/1), em_onda (0/1), fonte_tmax` (só quando há `dados/clima/`) |
| `ondas_calor_episodios.csv` | `inicio, fim, dias, nivel (amarelo/laranja/vermelho), tmax_max, excesso_max, excesso_medio`, e nas ondas `<grupo>_observado, <grupo>_esperado` para `resp`, `cardio`, `cardiorresp` |
| `ondas_calor_defasagem.csv` | `exposicao (onda/dia_quente), desfecho, defasagem (0–7 ou 0-7 acumulado), rr, ic95_inf, ic95_sup, p, dias_expostos` |

Cenários: `completa` (2015–2025, principal), `sem_2020_2021` e `sem_2025` (sensibilidade).

## `docs/dados.json`

Esquema descrito no início de `painel/gerar_dados_html.py` (versão 5; `calor` traz as ondas de calor, ou `{"disponivel": false}` sem `dados/clima/`). Temperatura: `clima/LEIA-ME.md`.
