# Metodologia

Versão de dados de referência: **coleta-2026-12-22** (`dados/corrigida/coleta_versao.json`).

## 1. Fonte e recorte

| Item | Definição |
|---|---|
| Base | Sistema de Informações Hospitalares do SUS (SIH/SUS), arquivos RD (AIH reduzida) |
| Arquivos | `RDSPaamm.dbc`, FTP público do DATASUS (`/dissemin/publicos/SIHSUS/200801_/Dados`) |
| Unidade da federação | São Paulo (só arquivos RD de SP) |
| Município | residência do paciente: `MUNIC_RES = 350750` (Botucatu) |
| Diagnóstico | principal (`DIAG_PRINC`), 3 primeiros caracteres |
| Data | data de internação (`DT_INTER`), 01/01/2015 a 31/12/2025 |
| Grupos | J00–J99 respiratórias; I00–I99 cardiovasculares; A00–A09 diarreicas e infecciosas intestinais |

Os grupos CID-10 são os definidos no projeto e não foram alterados nesta versão.

## 2. Extração (extrator corrigido)

1. Para cada ano do período, lê os 12 arquivos do próprio ano e os 12 seguintes (janela posterior,
   `MESES_EXTRA = 12`). Os arquivos RD são organizados por **competência** (mês de processamento):
   uma internação de dezembro costuma aparecer nos arquivos de janeiro a março do ano seguinte.
2. Mantém só residentes de Botucatu com diagnóstico principal num dos três grupos.
3. Retira AIHs de continuação de longa permanência (`IDENT = 5`).
4. Retira AIHs repetidas (mesmo `N_AIH` em mais de uma competência), mantendo a primeira.
5. Descarta datas de internação inválidas ou fora do período.
6. Conta internações por dia e preenche com zero os dias sem registro.

Na coleta de referência, as etapas 3 e 4 não retiraram nenhum registro (31.560 lidos; 28.922 dentro
do período). A extração para com erro se faltar um arquivo do período e, nesta versão, também quando a
janela posterior de algum ano for menor que a planejada (opção `--aceitar-janela-incompleta` para
seguir registrando o estado). A coleta de referência leu os arquivos até a competência 2026-10: 2025
teve 10 dos 12 meses de janela posterior.

**Unidade de análise:** registro de internação (AIH) após as exclusões acima. Não é número de pacientes.

## 3. Série original (relatório final) e série corrigida

O extrator do relatório final lia só os 12 arquivos do próprio ano. Na comparação com a série corrigida
(mesmo recorte):

| Grupo | Original | Corrigida | Diferença |
|---|---:|---:|---:|
| Respiratórias | 13.861 | 14.291 | +430 (+3,1%) |
| Cardiovasculares | 12.958 | 14.254 | +1.296 (+10,0%) |
| Diarreicas | 363 | 377 | +14 (+3,9%) |

As internações recuperadas estão todas entre julho e dezembro (respiratórias: 386 das 430 em dezembro;
cardiovasculares: 601 em dezembro, 312 em novembro, 248 em outubro, 100 em setembro). Em nenhum dia a série
corrigida tem menos internações que a original. A diferença é recuperação de registros, não variação
temporal das internações. Fonte: `docs/exportacoes/comparacao_extratores.csv`.

## 4. Análise principal

Decisão registrada em 22/12/2026 (`documentacao/DECISOES_PENDENTES.md`), numa revisão do método feita
**depois de observar os dados**. Até a versão `31ef47a` a análise principal era a do relatório final
(Mann-Kendall sazonal supondo meses independentes, sem ajuste para testes múltiplos).

- **Perfil sazonal descritivo, por estação do ano** (pedido da orientação em 22/12/2026): média de
  internações por dia em cada estação, com zeros; faixa entre a menor e a maior média anual da estação.
  Estações do hemisfério Sul com as datas aproximadas usadas no painel do relatório final: verão de 21/12 a
  19/03, outono de 20/03 a 20/06, inverno de 21/06 a 21/09 e primavera de 22/09 a 20/12. Cada ano civil
  reúne as duas partes do seu verão (01/01–19/03 e 21/12–31/12), como no calendário do relatório; assim
  nenhum verão fica incompleto nas pontas da série, mas o "verão de 2023" mistura o fim do verão 2022/23 e o
  começo do 2023/24. Não há teste de presença de sazonalidade. O Mann-Kendall sazonal continua usando os
  12 meses como "estações" do teste.
- **Mann-Kendall anual** sobre os totais anuais, com correção de empates e correção de continuidade;
  tau = S / [n(n−1)/2]; p bicaudal pela aproximação normal.
- **Inclinação de Theil-Sen** (mediana das inclinações entre pares) e intercepto de Conover, com
  **intervalo de confiança de 95% pelo método de Sen (1968)**. O intervalo supõe anos independentes; há
  correlação de ≈0,58 entre anos seguidos nas respiratórias e cardiovasculares, então ele pode estar
  estreito demais. A ressalva acompanha o intervalo no painel e deve acompanhá-lo no artigo.
- **Mann-Kendall sazonal com dependência entre meses** (Hirsch e Slack, 1984) sobre os totais mensais:
  soma dos S de cada mês, variância com as covariâncias entre os meses estimadas pelos postos; inclinação
  sazonal de Theil-Sen em internações por mês, por ano, com intervalo que usa a mesma variância.
- **Teste principal:** o Mann-Kendall sazonal com dependência, sem ajuste. O **ajuste de Holm** na família de 6
  testes da série completa (3 anuais e 3 sazonais com dependência) é complementar e aparece ao lado.
- **Taxas brutas por 100 mil habitantes**, só descritivas (`dados/populacao/`): estimativas do IBGE de 2015 a
  2021, 2024 e 2025 (SIDRA, tabela 6579), Censo 2022 (tabela 4714) e, para 2023, sem estimativa publicada, a
  média de 2022 e 2024. A taxa de um período é a soma das internações dividida pela soma das populações.
- **Ao lado, para comparação com o relatório final:** Mann-Kendall sazonal supondo meses independentes
  (Hirsch, Slack e Smith, 1982).
- **Dias com contagem elevada:** para cada dia, limiar de Poisson com média igual à média diária do mesmo
  mês e ano; sinaliza contagem ≥ menor k com P(X ≥ k) ≤ 0,01. Recurso visual do painel, não resultado.

Resultados da série corrigida completa (`docs/exportacoes/estatisticas.csv`):

| Grupo | MK anual p (Holm) | Theil-Sen anual (IC 95%) | MK sazonal com dependência p (Holm) | Sazonal supondo independência p |
|---|---|---|---|---|
| Respiratórias | 0,087 (0,434) | 59,9 (−28,0 a 99,9)/ano | 0,0094 (0,057) | 6,6 × 10⁻¹¹ |
| Cardiovasculares | 0,350 (1) | 8,0 (−5,8 a 30,5)/ano | 0,088 (0,434) | 0,0059 |
| Diarreicas | 0,938 (1) | 0,1 (−4,0 a 3,5)/ano | 0,781 (1) | 0,644 |

## 5. Outras análises

Implementadas em `painel/analise.py` e conferidas contra `scipy.stats.theilslopes` e `pymannkendall`
(`validacao/conferencia_independente.py`):

- **Autocorrelação:** lag 1 dos totais anuais (com o limite aproximado ±1,96/√n) e correlação de Pearson
  entre anos seguidos; autocorrelação dos resíduos mensais depois de tirar a média de cada mês.
- **Mann-Kendall anual com correções para autocorrelação** (Hamed e Rao; Yue e Wang; pré-branqueamento),
  calculadas com `pymannkendall` em `validacao/` e gravadas em `validacao/mk_anual_corrigido.json`. Com
  11 anos elas discordam muito entre si (respiratórias: p 0,025, 0,0005 e 0,47), então ficam **só como
  análise de sensibilidade**, sem entrar no resultado.
- **Diagnóstico dos dias com contagem elevada:** número de dias que o modelo sinalizaria só pelo acaso
  (soma de P(X ≥ limiar) em todos os dias) e razão variância/média dentro de cada mês.
- **Sensibilidade:** sem 2020–2021 e sem 2025. A série do extrator original só aparece na comparação entre
  extratores (seção 3); o painel e as exportações usam só a série corrigida.

## 6. Recortes

- **2020–2021:** recorte analítico dos dois anos civis com maior efeito da pandemia de COVID-19 sobre a
  rede hospitalar; não delimita a duração da pandemia. A exclusão é análise de sensibilidade. A
  classificação é pelo diagnóstico principal: internações por COVID-19 codificadas fora de J00–J99 (por
  exemplo B34.2 ou U07.1) não entram nas respiratórias.
- **2025:** sujeito a revisão porque a janela posterior da coleta de referência teve 10 dos 12 meses
  (até a competência 2026-10). Não é um ano civil incompleto: todos os dias de 2025 estão na série.

## 6a. Ondas de calor (exploratório)

Código em `painel/ondas_calor.py`; temperatura em `clima/` (ver `clima/LEIA-ME.md`).

- **Temperatura:** máxima diária só da estação automática A705 Bauru, do INMET (decisão da orientação,
  22/12/2026), dia local UTC−3, mínimo de 18 horas válidas. Dias sem dado ficam sem dado (135 em
  2015–2025) e interrompem a sequência; não são preenchidos com outra estação.
- **Material de sensibilidade (só no repositório, fora do painel):** outras estações próximas
  (`validacao/comparacao_estacoes.md`) e anomalias ponderadas por Thiessen e inverso da distância sobre
  o território do município (`clima/ponderar_estacoes.py`, `validacao/comparacao_ponderada.md`). Ver
  [FALHA_ESTACAO_INMET.md](FALHA_ESTACAO_INMET.md).
- **Dia quente:** máxima do dia pelo menos 5 °C acima da temperatura máxima média do mês (média das
  máximas diárias daquele mês do ano). Referência: média da própria estação em 2015–2025 ou, se fornecida,
  a Normal Climatológica 1991–2020 do INMET (a outra entra como sensibilidade).
- **Onda de calor:** pelo menos 5 dias quentes seguidos (definição do INMET citada pelo IEA/USP, 2025). Os
  alertas do INMET vão por duração (2 a 3 dias amarelo, 3 a 5 laranja, mais de 5 vermelho); como as faixas
  se sobrepõem, cada limite vai para a classe mais grave: 2 dias amarelo, 3–4 laranja, 5 ou mais onda de
  calor. Um dia sem dado interrompe a sequência; um episódio que atravessa o ano conta no ano em que começa.
- **Relação com as internações:** contagem diária de respiratórias, cardiovasculares e da soma das duas
  (série corrigida), em regressão de Poisson com sobredispersão (quasi-Poisson; dispersão estimada pelo
  qui-quadrado de Pearson, nunca abaixo de 1), com um coeficiente por defasagem de 0 a 7 dias da exposição,
  estratos de ano e mês (desenho de estratos de tempo, que controla sazonalidade e tendência) e dia da
  semana. Resultado: razão de taxas (RR) por defasagem e acumulada em 0–7 dias, com IC 95%. Duas exposições:
  dia dentro de onda de calor e qualquer dia quente. Implementação própria (IRLS em numpy), igual ao
  `statsmodels` nos testes.
- **Observado e esperado:** para cada onda, internações do início até 7 dias depois do fim, contra o
  esperado pela média diária dos dias não expostos do mesmo mês e ano.
- **Interpretação:** exploratória. Poucas ondas dão intervalos largos; há 8 defasagens × 3 desfechos × 2
  exposições sem ajuste para múltiplos testes; associação não é causa.

## 7. Software

Python (pandas, numpy) para extração e análise; `painel/gerar_dados_html.py` grava `docs/dados.json` e
`docs/exportacoes/` de forma determinística; a página `docs/index.html` usa Apache ECharts e só desenha
e soma. Versões em [AMBIENTE.md](AMBIENTE.md).

## Referências

- Hirsch RM, Slack JR, Smith RA. Techniques of trend analysis for monthly water quality data. Water Resour Res. 1982;18(1):107-21.
- Hirsch RM, Slack JR. A nonparametric trend test for seasonal data with serial dependence. Water Resour Res. 1984;20(6):727-32.
- Sen PK. Estimates of the regression coefficient based on Kendall's tau. J Am Stat Assoc. 1968;63(324):1379-89.
- Holm S. A simple sequentially rejective multiple test procedure. Scand J Stat. 1979;6(2):65-70.
- Kendall MG. Rank correlation methods. 4th ed. London: Griffin; 1975.
- Ferreira LS, Di Giulio GM, Chaves RB, Metzger JP, organizadores. Ondas de calor e soluções baseadas na natureza. São Paulo: IEA-USP; IPA-Semil; 2025. (Série Biota Síntese: Nota Técnico-Científica 6).
- Instituto Nacional de Meteorologia (INMET). Glossário meteorológico: onda de calor. Brasília: INMET; [s.d.].
- Armstrong BG, Gasparrini A, Tobias A. Conditional Poisson models: a flexible alternative to conditional logistic case cross-over analysis. BMC Med Res Methodol. 2014;14:122.
