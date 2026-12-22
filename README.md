# Internações hospitalares em Botucatu/SP (SIH/SUS, 2015–2025)

Pipeline aberto que transforma os arquivos públicos do SIH/DATASUS em uma série diária de internações de
residentes de **Botucatu/SP** (código IBGE 350750) e analisa sazonalidade, tendência e ondas de calor.
Projeto PIBIC/CNPq no INPE.

**Painel:** https://guilhermedopp.github.io/datasus-botucatu-pibic/

| Grupo | CID-10 | Internações 2015–2025 |
|---|---|---:|
| Respiratórias | J00–J99 | 14.291 |
| Cardiovasculares | I00–I99 | 14.254 |
| Diarreicas e infecciosas intestinais | A00–A09 | 377 |

Versão dos dados: **coleta-2026-12-22** (arquivos RD até a competência 2026-10; 2025 sujeito a revisão).

## Fluxo de trabalho

![Fluxo do projeto: o ramo das internações (coleta, conversão, filtragem, limpeza e série diária) e o da temperatura (coleta, máxima diária, dia quente e onda de calor) se juntam na análise e seguem para verificação e publicação](documentacao/figuras/fluxo_completo.png)

## Principais resultados

- **Correção do fim de ano:** o SIH organiza os arquivos pelo mês de processamento, não pelo da internação.
  Ler também os 12 meses seguintes a cada ano recuperou 3,1% das internações respiratórias, 10,0% das
  cardiovasculares e 3,9% das diarreicas, todas no segundo semestre.
- **Sazonalidade:** as respiratórias têm a maior média no outono (4,60 por dia) e a menor no verão (2,80).
- **Tendência:** há indício de aumento nas respiratórias no Mann-Kendall sazonal (p = 0,0094), que não se
  mantém abaixo de 0,05 na análise complementar, com o ajuste de Holm (p = 0,057). O teste anual não indica tendência a 5% em nenhum grupo.
- **Ondas de calor (exploratório):** 6 ondas, somando 46 dias. A relação com as internações é inconclusiva:
  razão de taxas de 1,11 (IC 95% 0,85–1,45) nas respiratórias e 1,13 (0,87–1,46) nas cardiovasculares.

São contagens de internações pelo SUS, não taxas nem número de pacientes. Ver
[Limitações](documentacao/LIMITACOES.md).

## Painel

| Aba | O que mostra |
|---|---|
| Visão geral | Totais do período, internações por mês e por ano |
| Calendário | Cada dia de 2015 a 2025, com o detalhe do dia e do mês |
| Sazonalidade | Média diária por estação do ano, com destaque da estação escolhida |
| Tendências | Mann-Kendall, Theil-Sen e análises de sensibilidade, com explicação de cada estatística |
| Ondas de calor | As ondas identificadas, a temperatura e as internações nos dias seguintes |
| Dados e método | Downloads, correção do extrator, metodologia, limitações e como citar |

É uma página estática (HTML, JavaScript e Apache ECharts, sem etapa de build). Os filtros ficam no endereço,
então dá para compartilhar uma visualização, e os gráficos podem ser baixados em PNG e SVG.

## Como rodar

Python 3.11 ou mais novo.

```
pip install -r requirements.txt
python painel/gerar_dados_html.py      # docs/dados.json e docs/exportacoes/ a partir de dados/
python -m http.server -d docs 8000     # painel em http://localhost:8000
python -m pytest                       # testes
```

Para baixar os dados de novo:

```
python extrator/extrator.py            # arquivos RD do DATASUS (vários GB)
python clima/baixar_inmet.py           # temperatura do INMET
```

Passo a passo, testes da página e versões em [documentacao/REPRODUCAO.md](documentacao/REPRODUCAO.md).
Estação do INMET e critério das ondas em [clima/LEIA-ME.md](clima/LEIA-ME.md).

## Estrutura

```
clima/          baixar_inmet.py (temperatura máxima diária do INMET para as ondas de calor), LEIA-ME.md
extrator/       extrator.py (baixa os RD e gera a série diária), versao_coleta.py, comum.py, teste_extrator.py
dados/
  original/      série do extrator do relatório final (só para comparação)
  corrigida/     série do extrator corrigido (principal), coleta e versão da coleta
  clima/         temperatura diária do INMET (gerada por clima/baixar_inmet.py)
painel/          analise.py (contas), ondas_calor.py (ondas de calor e defasagem), gerar_dados_html.py (dados.json e CSV), gerar_fluxograma.py,
                 dashboard.py (painel Streamlit), teste_painel.py
docs/            painel em HTML para o GitHub Pages: index.html, dados.json, exportacoes/,
                 assets/ (painel.css, painel.js, calculos.js, fluxograma e vendor/ com ECharts e fontes)
testes/          testes dos dados, das estatísticas, do JSON e da página
validacao/       versão de referência e conferência independente das estatísticas
documentacao/    metodologia, limitações, dicionário, reprodução, ambiente, licenças, JHI, decisões pendentes, figuras
ferramentas/     empacotar_arquivo.py (pacote para depósito com DOI)
materiais/       materiais de terceiros e documentos do projeto (fora do pacote de depósito)
```

## Documentação

- [Metodologia](documentacao/METODOLOGIA.md) · [Limitações](documentacao/LIMITACOES.md) ·
  [Dicionário de dados](documentacao/DICIONARIO.md)
- [Reprodução e testes](documentacao/REPRODUCAO.md) · [Ambiente e versões](documentacao/AMBIENTE.md)
- [Licenças](documentacao/LICENCAS.md) · [Uso no artigo (JHI)](documentacao/JHI.md) ·
  [Decisões pendentes](documentacao/DECISOES_PENDENTES.md) · [Registro de alterações](CHANGELOG.md)

## Licenças

Código sob a licença MIT (`LICENSE`); dados derivados sob CC BY 4.0 (`LICENSE-DADOS.md`). Fonte dos
dados: SIH/SUS, Ministério da Saúde/DATASUS.

## Como citar

Ver [CITATION.cff](CITATION.cff). Ainda sem DOI.

## Observações

- **Conferência com o TabNet (22/12/2026):** 28.922 internações contra 28.949 (27 a menos; 0,1%). Ver
  [validacao/comparacao_tabnet.md](validacao/comparacao_tabnet.md).
- **Taxas brutas por 100 mil** com a população do IBGE em `dados/populacao/`: respiratórias de 823,4 para 1.125,7 por 100 mil ao ano entre 2015–2019 e 2022–2025 (+37%), cardiovasculares de 896,7 para 906,6 (+1%).
  As análises de tendência continuam nas contagens.
- A série diária publicada traz só o total de cada grupo, sem identificação de pacientes; a faixa etária é
  publicada apenas por mês. Os registros individuais que o extrator grava ficam em `dados_brutos/`, fora do git.
- A série do extrator do relatório final está em `dados/original/`, só para comparação. Ver
  [documentacao/METODOLOGIA.md](documentacao/METODOLOGIA.md).
