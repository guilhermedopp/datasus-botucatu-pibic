# Temperatura do INMET e ondas de calor

## O que faz

`baixar_inmet.py` monta a temperatura máxima diária de Botucatu/SP de 2014 a 2025 a partir das estações
do INMET e grava em `dados/clima/`. Depois, `painel/gerar_dados_html.py` identifica as ondas de calor,
relaciona com as internações e acrescenta a aba **Ondas de calor** ao painel.

```
python clima/baixar_inmet.py           # baixa os dados históricos do INMET (12 zips, um por ano)
python painel/gerar_dados_html.py      # recalcula docs/dados.json e as exportações
python -m pytest                       # testes
```

Os zips ficam em `dados_brutos/inmet/` (fora do git). Se o download falhar no seu computador, baixe
cada ano em https://portal.inmet.gov.br/dadoshistoricos (arquivo `AAAA.zip`), ponha os 12 arquivos
(2014 a 2025) em `dados_brutos/inmet/` e rode o script de novo: ele não baixa o que já existe.

## Estação

O script lê o cabeçalho de todas as estações automáticas dos zips, calcula a distância até o centro de
Botucatu (−22,8858; −48,4450) e mostra as 6 mais próximas com a cobertura de 2015 a 2025. A principal é
a **A705 Bauru** (83,9 km): a mais próxima, A741 Barra Bonita, não tem dado de 25/05/2020 a 26/04/2022
(ver [FALHA_ESTACAO_INMET.md](../documentacao/FALHA_ESTACAO_INMET.md)). Por decisão da orientação
(22/12/2026), a série usa só os dados de Bauru: os dias sem dado não são preenchidos. Com `--preencher`,
a mais próxima depois da principal preenche esses dias (valor dela + diferença média entre as duas
naquele mês do ano), marcados como `preenchida`. Para outra estação: `--estacao A7xx`; para a regra da
mais próxima com pelo menos 70% dos dias com máxima: `--estacao auto`.

Também dá para usar um arquivo diário do BDMEP (https://bdmep.inmet.gov.br), por exemplo de uma
estação convencional, desde que tenha a data e a temperatura máxima diária:

```
python clima/baixar_inmet.py --bdmep caminho/do/arquivo.csv
```

Confira em `dados/clima/estacoes.csv` a distância e a cobertura: uma estação a dezenas de quilômetros
não representa bem o município, e isso entra nas limitações do artigo.

## Temperatura ponderada entre estações (Thiessen e IDW)

Material de sensibilidade, só no repositório: o painel e o artigo usam só Bauru.

`python clima/ponderar_estacoes.py` usa `tmax_estacoes_proximas.csv` e o limite do município do IBGE
(`dados/clima/limite_botucatu_ibge.geojson`, API de malhas v3, qualidade mínima: 1.475 km² medidos
contra 1.482,9 km² oficiais) para montar duas séries de sensibilidade:

- **Thiessen:** peso de cada estação = fração da área do município mais perto dela. Com todas as
  estações: Barra Bonita 59,7% e Avaré 40,3%. Quando as duas faltam (mai/2020 a abr/2022), Bauru 56,5%,
  Piracicaba 42,4% e São Miguel Arcanjo 1,1%.
- **IDW:** inverso do quadrado da distância, na média dos pontos do município.

Os pesos são refeitos a cada dia com as estações que têm dado. O que se pondera é a anomalia de cada
estação (máxima menos a média das máximas do mês na própria estação), e não a temperatura: assim a
diferença fixa entre estações, como a de altitude, não entra na média nem cria saltos quando uma
estação falta. Resultados em `validacao/comparacao_ponderada.md`.

## Máxima diária

Estações automáticas: maior valor de "TEMPERATURA MÁXIMA NA HORA ANT." nas horas do dia local
(UTC−3); se essa coluna faltar, a maior temperatura horária. O dia só recebe valor com pelo menos 18
horas válidas.

## Referência da "temperatura máxima média mensal"

Média das temperaturas máximas diárias de cada mês do ano (12 valores). Duas opções:

- **Padrão:** média da própria estação em 2015–2025. É coerente com a estação usada, mas a referência é
  o clima recente (mais quente), o que tende a dar menos ondas que uma normal antiga.
- **Normal Climatológica 1991–2020 do INMET:** se existir `dados/clima/normal_tmax.csv`, ela passa a ser
  a referência e a média do período aparece como sensibilidade. Formato:

  ```
  mes,tmax_media
  1,28.3
  2,28.4
  ...
  12,28.6
  ```

  Os valores vêm da planilha de Normais Climatológicas do Brasil 1991–2020 (portal do INMET), variável
  temperatura máxima, para a estação escolhida. As normais são, em geral, de estações convencionais:
  anote no artigo se a normal e a série diária vêm de estações diferentes.

## Arquivos gerados em `dados/clima/`

| Arquivo | Conteúdo |
|---|---|
| `temperatura_diaria.csv` | `data, tmax, tmin, horas_validas, fonte_tmax (principal / preenchida / sem_dado), estacao` |
| `estacoes.csv` | estações mais próximas: nome, UF, coordenadas, distância, anos, cobertura |
| `clima_versao.json` | estação, preenchimento, SHA-256 dos zips, dias por origem e dias sem dado por ano |

Fonte: Instituto Nacional de Meteorologia (INMET), dados históricos das estações automáticas.
