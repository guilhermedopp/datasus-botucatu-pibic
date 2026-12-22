# Estação do INMET para as ondas de calor: falha em Barra Bonita e escolha de Bauru

## Decisão (22/12/2026)

A orientação decidiu usar **só os dados da estação A705 Bauru**. O painel e o artigo usam Bauru sem
preenchimento por outra estação: 135 dias de 2015–2025 ficam sem dado (45 em 2018, 6 em 2021 e 84 em
2022). As ondas e o resultado não mudam: 6 ondas, 46 dias; RR acumulado de 0 a 7 dias
respiratórias 1,11 (0,85–1,45), cardiovasculares 1,13 (0,87–1,46), as duas 1,12 (0,93–1,35).

O resto deste documento, a comparação com as outras estações (`validacao/comparacao_estacoes.md`) e as
séries ponderadas por Thiessen e inverso da distância (`validacao/comparacao_ponderada.md`) ficam no
repositório como material de sensibilidade e não aparecem no painel. Os números abaixo da comparação de
Bauru com Barra Bonita foram calculados com o preenchimento entre as duas, usado antes da decisão.

## Resumo

A estação automática mais próxima de Botucatu, **A741 Barra Bonita** (47,5 km), não tem dado de
25/05/2020 a 26/04/2022. Por isso a principal passou a ser a **A705 Bauru** (83,9 km), que tem a série
quase completa. Com as duas estações saem 6 ondas de calor, e as internações não mudam de forma clara
nos 7 dias seguintes.

## A falha em Barra Bonita

`clima/baixar_inmet.py` escolhia como principal a estação mais próxima com pelo menos 70% dos dias com
temperatura máxima em 2015–2025, e essa era Barra Bonita (80,4%). Ela fica sem dado de 25/05/2020 a
26/04/2022 (702 dias seguidos), e a A725 Avaré, que preenchia as falhas, também não cobre esse
período. No total, 714 dos 4.018 dias de 2015–2025 (18%) ficavam sem temperatura máxima:

| Ano | Dias sem máxima |
|---|---|
| 2018 | 12 |
| 2020 | 221 |
| 2021 | 365 |
| 2022 | 116 |
| demais | 0 |

Consequências:

- **Ondas perdidas.** Nenhuma onda de meados de 2020 ao início de 2022 entrava na contagem. Com Bauru
  aparece uma onda de 8 dias de 26/09 a 03/10/2020, com máxima de 40,4 °C.
- **Menos dias de onda.** A análise com defasagem já tem pouco poder com poucas ondas.
- **Distribuição no tempo distorcida.** 5 das 6 ondas caíam em 2023–2024, em parte porque 2020–2022
  estava vazio.

## Comparação das duas estações

Critério: máxima 5 °C ou mais acima da média das máximas do mês (referência 2015–2025 da própria
estação); onda = 5 dias seguidos ou mais.

| | A741 Barra Bonita | A705 Bauru (principal) |
|---|---|---|
| Distância de Botucatu | 47,5 km | 83,9 km |
| Dias sem máxima em 2015–2025 | 714 | 98 |
| Dias preenchidos pela outra estação | 73 (por Avaré) | 37 (por Barra Bonita) |
| Ondas (5 dias ou mais) | 6, total de 43 dias | 6, total de 46 dias |

Ondas:

| Onda | Barra Bonita | Bauru |
|---|---|---|
| out/2017 | 10–14/10, 5 dias | 10–14/10, 5 dias |
| set–out/2020 | sem dado | 26/09–03/10, 8 dias |
| set/2023 | 21–27/09, 7 dias | 21–27/09, 7 dias |
| nov/2023 | 11–18/11, 8 dias | 10–18/11, 9 dias |
| mai/2024 | 01–13/05, 13 dias | 01–09/05, 9 dias |
| ago/2024 | 16–20/08, 5 dias | 16–23/08, 8 dias |
| set/2024 | 22–26/09, 5 dias | não chega a 5 dias seguidos |

Risco relativo acumulado nas defasagens de 0 a 7 dias depois de dia de onda (IC 95%):

| Desfecho | Barra Bonita | Bauru |
|---|---|---|
| Respiratório | 1,13 (0,87–1,47) | 1,11 (0,85–1,45) |
| Cardiovascular | 1,07 (0,81–1,42) | 1,13 (0,87–1,46) |
| Cardiorrespiratório | 1,12 (0,92–1,35) | 1,12 (0,93–1,36) |

Todos os intervalos incluem 1. Com Barra Bonita, duas defasagens isoladas depois da onda tinham dado
p < 0,05 (respiratório 4 dias depois, RR 1,86; cardiorrespiratório 1 dia depois, RR 1,35). Com Bauru
nenhuma dá, o que confirma que eram ruído: são 48 testes e algumas defasagens com p < 0,05 são
esperadas por acaso. Com dia quente (sem exigir onda), Bauru tem dois casos no limite no grupo
cardiorrespiratório: no mesmo dia (RR 1,07; p = 0,04) e 7 dias depois (RR 0,94; p = 0,046).

### Barra Bonita: 6 ondas (decisão de 22/12/2026)

No artigo, Barra Bonita entra com **6 ondas**: a série como o script a monta, com os dias sem dado
preenchidos por Avaré. Sem esse preenchimento aparece uma sétima, de 19 a 25/09/2015, que fica no
limite do critério: a média das máximas de setembro cai de 30,83 para 30,76 °C, o limiar cai de 35,83
para 35,76 °C, e o dia 21/09/2015 (35,8 °C) passa a contar como dia quente, juntando dois episódios
curtos numa onda de 7 dias. `validacao/comparacao_estacoes.md` usa a mesma série de 6 ondas e explica
essa diferença numa nota.

## Por que Bauru

- Série quase completa (96,6% dos dias com máxima, 98 dias sem dado depois do preenchimento) e inclui
  a onda de 2020.
- O resultado é o mesmo com as duas estações, então a escolha não muda a conclusão.
- Custo: Bauru está mais longe (83,9 km) e Botucatu fica num planalto, então a temperatura de Bauru
  pode não representar tão bem a da cidade. Isso entra nas limitações.

## Como reproduzir

```
python clima/baixar_inmet.py                   # A705 Bauru (padrão), sem preenchimento
python clima/baixar_inmet.py --preencher       # Bauru preenchida com A741 (como antes da decisão)
python clima/baixar_inmet.py --estacao A741    # sensibilidade: Barra Bonita
python clima/baixar_inmet.py --estacao auto    # regra da mais próxima com boa cobertura
python painel/gerar_dados_html.py
python validacao/comparar_estacoes.py          # compara as estações sem baixar de novo
```

`baixar_inmet.py` grava também `dados/clima/tmax_estacoes_proximas.csv` (máxima das 6 estações, sem
preenchimento). `validacao/comparar_estacoes.py` usa esse arquivo e grava
`validacao/comparacao_estacoes.md`: ondas, datas e RR acumulado de cada estação e de Barra Bonita com a
falha preenchida por Bauru, e a concordância dos dias quentes entre Barra Bonita e Bauru.

Estações candidatas (de `dados/clima/estacoes.csv`):

| Código | Estação | Distância | Cobertura 2015–2025 |
|---|---|---|---|
| A741 | Barra Bonita | 47,5 km | 80,4% |
| A725 | Avaré | 56,2 km | 71,6% |
| A705 | Bauru | 83,9 km | 96,6% |
| A726 | Piracicaba | 86,6 km | 74,1% |
| A713 | Sorocaba | 106,4 km | 77,3% |
| A715 | São Miguel Arcanjo | 111,2 km | 84,4% |

## Correções no download

Para conseguir baixar os dados, `baixar_inmet.py` passou a:

- mandar um User-Agent de navegador (sem ele, o portal do INMET derruba a conexão);
- conferir o tamanho de cada zip com o anunciado pelo servidor e tentar de novo até 3 vezes (o
  servidor às vezes fecha a conexão no meio sem erro; 2024 e 2025 chegaram cortados na primeira vez).
