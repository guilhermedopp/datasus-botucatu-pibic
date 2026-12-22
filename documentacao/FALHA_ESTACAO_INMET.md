# Falha de dados na estação do INMET (ondas de calor)

## O que aconteceu

`clima/baixar_inmet.py` escolheu como estação principal a **A741 Barra Bonita**, a 47,5 km de
Botucatu: é a mais próxima com pelo menos 70% dos dias com temperatura máxima em 2015–2025. A segunda
mais próxima, **A725 Avaré** (56,2 km), preenche os dias sem dado.

Barra Bonita **não tem dado de 25/05/2020 a 26/04/2022** (702 dias seguidos), e Avaré também não
cobre esse período. No total, 714 dos 4.018 dias de 2015–2025 (18%) ficaram sem temperatura máxima:

| Ano | Dias sem máxima |
|---|---|
| 2018 | 12 |
| 2020 | 221 |
| 2021 | 365 |
| 2022 | 116 |
| demais | 0 |

Só 73 dias foram preenchidos por Avaré (57 em 2015 e 16 em 2018).

## Por que isso importa

- **Ondas perdidas.** Nenhuma onda de calor de meados de 2020 ao início de 2022 entra na contagem. O
  calor de setembro e outubro de 2020 no interior de SP, por exemplo, não aparece.
- **Pouco poder estatístico.** Com 6 ondas (43 dias de onda), a análise com defasagem tem pouco poder.
  O resultado "sem efeito significativo" pode vir da falta de dias de onda, não da ausência de efeito.
- **Distribuição no tempo distorcida.** 5 das 6 ondas caem em 2023–2024, em parte porque 2020–2022
  está vazio.

## Resultado com Barra Bonita (para registro)

Critério: máxima 5 °C ou mais acima da média das máximas do mês (referência 2015–2025 da própria
estação); onda = 5 dias seguidos ou mais.

| Onda | Dias | Máxima |
|---|---|---|
| 10–14/10/2017 | 5 | 38,2 °C |
| 21–27/09/2023 | 7 | 40,9 °C |
| 11–18/11/2023 | 8 | 40,6 °C |
| 01–13/05/2024 | 13 | 34,7 °C |
| 16–20/08/2024 | 5 | 35,5 °C |
| 22–26/09/2024 | 5 | 39,3 °C |

Risco relativo acumulado nas defasagens de 0 a 7 dias depois de dia de onda:

| Desfecho | RR | IC 95% | p |
|---|---|---|---|
| Respiratório | 1,14 | 0,88–1,47 | 0,34 |
| Cardiovascular | 1,07 | 0,81–1,42 | 0,64 |
| Cardiorrespiratório | 1,12 | 0,92–1,35 | 0,26 |

Três defasagens isoladas deram p < 0,05: respiratório 4 dias depois da onda (RR 1,86; p = 0,002),
cardiorrespiratório 1 dia depois da onda (RR 1,35; p = 0,047) e respiratório 1 dia depois de dia
quente (RR 1,13; p = 0,007). São 48 testes ao todo, então algumas defasagens com p < 0,05 eram
esperadas por acaso. A de 4 dias está entre defasagens abaixo de 1 (0,75 e 0,69), o que indica ruído.

## O que falta fazer

Comparar com **A705 Bauru** (83,9 km, 96,6% dos dias com máxima). Com os zips já baixados, rodar
de novo o script grava também `dados/clima/tmax_estacoes_proximas.csv` (máxima das 6 estações, sem
preenchimento), e a comparação sai sem baixar nada:

```
python clima/baixar_inmet.py
python validacao/comparar_estacoes.py
```

A saída (`validacao/comparacao_estacoes.md`) traz, para cada estação e para Barra Bonita com a falha
preenchida por Bauru, as ondas, as datas e o RR acumulado, e a concordância dos dias quentes entre
Barra Bonita e Bauru.

- **Se der parecido:** o resultado é robusto; fica Barra Bonita (mais perto) e Bauru entra como
  sensibilidade.
- **Se mudar:** as ondas de 2020–2022 fazem diferença e Bauru passa a ser a principal.

Se a comparação não for feita, a falha precisa entrar nas limitações do artigo: o número de ondas em
2020–2022 está subestimado.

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
