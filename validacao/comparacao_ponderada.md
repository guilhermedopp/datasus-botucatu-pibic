# Temperatura ponderada entre estações (Thiessen e IDW)

Gerado por `clima/ponderar_estacoes.py`. Pesos sobre 1470 pontos (grade de 1 km) dentro do limite do município (IBGE). Pondera as anomalias de cada estação em relação à própria média mensal; pesos recalculados a cada dia com as estações disponíveis.

## Pesos com todas as estações

| estação | thiessen | idw |
|---|---|---|
| A741 BARRA BONITA (48 km) | 59.7% | 36.6% |
| A725 AVARE (56 km) | 40.3% | 29.7% |
| A705 BAURU (84 km) | 0.0% | 10.9% |
| A726 PIRACICABA (87 km) | 0.0% | 10.4% |
| A713 SOROCABA (106 km) | 0.0% | 6.4% |
| A715 SAO MIGUEL ARCANJO (111 km) | 0.0% | 5.9% |

## Ondas e RR acumulado de 0 a 7 dias

| série | cobertura | ondas | dias em onda | Resp. | Cardio. | Cardiorresp. |
|---|---|---|---|---|---|---|
| thiessen | 99.5% | 6 | 48 | 1.09 (0.84–1.41) | 1.07 (0.82–1.38) | 1.08 (0.90–1.30) |
| idw | 99.5% | 6 | 45 | 1.13 (0.87–1.47) | 1.00 (0.76–1.32) | 1.08 (0.89–1.30) |
| A705 | 96.6% | 6 | 46 | 1.11 (0.85–1.45) | 1.13 (0.87–1.46) | 1.12 (0.93–1.35) |

## Datas das ondas

- **thiessen:** 10/10/2017 (5 d); 26/09/2020 (8 d); 22/09/2023 (6 d); 11/11/2023 (8 d); 01/05/2024 (13 d); 16/08/2024 (8 d)
- **idw:** 10/10/2017 (5 d); 22/08/2021 (5 d); 22/09/2023 (6 d); 11/11/2023 (8 d); 01/05/2024 (13 d); 16/08/2024 (8 d)
- **A705:** 10/10/2017 (5 d); 26/09/2020 (8 d); 21/09/2023 (7 d); 10/11/2023 (9 d); 01/05/2024 (9 d); 16/08/2024 (8 d)
