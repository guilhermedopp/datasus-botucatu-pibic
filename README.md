# Internações hospitalares em Botucatu/SP (SIH/SUS, 2015–2025)

Pipeline aberto de extração, tratamento, análise e visualização das internações hospitalares do SUS
(SIH/DATASUS, arquivos RD de São Paulo) de residentes de **Botucatu/SP** (código IBGE 350750), de 2015 a
2025, em três grupos de diagnóstico principal. Projeto PIBIC/CNPq no INPE.

**Painel:** https://guilhermedopp.github.io/datasus-botucatu-pibic/

| Grupo | CID-10 | Internações 2015–2025 (série corrigida) |
|---|---|---:|
| Respiratórias | J00–J99 | 14.291 |
| Cardiovasculares | I00–I99 | 14.254 |
| Diarreicas e infecciosas intestinais | A00–A09 | 377 |

Versão dos dados: **coleta-2026-12-22** (arquivos RD até a competência 2026-10; 2025 sujeito a revisão).

## Estrutura

```
clima/          baixar_inmet.py (temperatura máxima diária do INMET para as ondas de calor), LEIA-ME.md
extrator/        extrator.py (baixa os RD e gera a série diária), versao_coleta.py, comum.py, teste_extrator.py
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
documentacao/    metodologia, limitações, dicionário, reprodução, ambiente, licenças, JHI, decisões pendentes
ferramentas/     empacotar_arquivo.py (pacote para depósito com DOI)
materiais/       materiais de terceiros e documentos do projeto (fora do pacote de depósito)
```

## Como rodar

```
pip install -r requirements.txt
python painel/gerar_dados_html.py      # docs/dados.json e docs/exportacoes/ a partir de dados/
python -m http.server -d docs 8000     # painel em http://localhost:8000
python -m pytest                       # testes
```

Nova coleta do DATASUS: `python extrator/extrator.py` (vários GB). Detalhes em
[documentacao/REPRODUCAO.md](documentacao/REPRODUCAO.md).

## Ondas de calor

A aba **Ondas de calor** identifica as ondas pelo critério do INMET (5 dias seguidos ou mais com a
máxima pelo menos 5 °C acima da média das máximas do mês) e relaciona com as internações respiratórias e
cardiovasculares nos 0 a 7 dias seguintes (exploratório). Precisa da temperatura do INMET:
`python clima/baixar_inmet.py` e depois `python painel/gerar_dados_html.py`. Ver
[clima/LEIA-ME.md](clima/LEIA-ME.md).

## Série original e série corrigida

O SIH organiza os arquivos RD pelo mês de processamento. O extrator do relatório final lia só os 12
arquivos do próprio ano e perdia internações do fim de cada ano processadas no ano seguinte. O extrator
corrigido lê os 12 meses seguintes, retira AIHs de longa permanência e repetidas e para com erro se
faltar arquivo. Diferença: +3,1% nas respiratórias, +10,0% nas cardiovasculares e +14 internações nas
diarreicas, todas no segundo semestre. Ver [documentacao/METODOLOGIA.md](documentacao/METODOLOGIA.md).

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

- Os totais ainda não foram conferidos com o TabNet.
- Os dados publicados são agregados por dia, sem identificação de pacientes. Os registros individuais
  que o extrator grava ficam em `dados_brutos/`, fora do git.
