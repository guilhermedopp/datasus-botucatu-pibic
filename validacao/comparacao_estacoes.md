# Comparação entre estações do INMET (ondas de calor)

Gerado por `validacao/comparar_estacoes.py`. RR acumulado de 0 a 7 dias depois de dia em onda (quasi-Poisson, estratos de ano e mês, dia da semana); referência = média da própria estação.

| série | cobertura | ondas | dias em onda | Resp. | Cardio. | Cardiorresp. |
|---|---|---|---|---|---|---|
| A741 (preenchida por A725) | 82.2% | 6 | 43 | 1.13 (0.87–1.47) | 1.07 (0.81–1.42) | 1.12 (0.92–1.35) |
| A725 | 71.6% | 8 | 59 | 1.04 (0.80–1.35) | 1.02 (0.79–1.31) | 1.04 (0.86–1.25) |
| A705 | 96.6% | 6 | 46 | 1.11 (0.85–1.45) | 1.13 (0.87–1.46) | 1.12 (0.93–1.35) |
| A726 | 74.1% | 6 | 38 | 1.16 (0.85–1.57) | 1.19 (0.87–1.61) | 1.19 (0.96–1.47) |
| A713 | 77.3% | 7 | 45 | 1.11 (0.85–1.45) | 1.13 (0.86–1.47) | 1.12 (0.93–1.35) |
| A715 | 84.4% | 12 | 84 | 1.01 (0.82–1.24) | 0.93 (0.75–1.15) | 0.97 (0.84–1.13) |
| A741 + A705 na falha | 97.6% | 6 | 46 | 1.05 (0.80–1.37) | 1.13 (0.87–1.48) | 1.10 (0.91–1.32) |

## Datas das ondas

- **A741 (preenchida por A725):** 10/10/2017 (5 d); 21/09/2023 (7 d); 11/11/2023 (8 d); 01/05/2024 (13 d); 16/08/2024 (5 d); 22/09/2024 (5 d)
- **A725:** 18/09/2015 (8 d); 10/10/2017 (5 d); 29/01/2019 (5 d); 15/09/2019 (5 d); 11/11/2023 (8 d); 01/05/2024 (13 d); 16/08/2024 (8 d); 07/09/2024 (7 d)
- **A705:** 10/10/2017 (5 d); 26/09/2020 (8 d); 21/09/2023 (7 d); 10/11/2023 (9 d); 01/05/2024 (9 d); 16/08/2024 (8 d)
- **A726:** 10/10/2017 (5 d); 30/01/2019 (5 d); 21/09/2023 (7 d); 11/11/2023 (8 d); 01/05/2024 (5 d); 16/08/2024 (8 d)
- **A713:** 16/09/2015 (9 d); 10/10/2017 (5 d); 22/09/2023 (6 d); 11/11/2023 (5 d); 01/05/2024 (9 d); 16/08/2024 (5 d); 08/09/2024 (6 d)
- **A715:** 13/04/2016 (6 d); 16/10/2016 (5 d); 08/09/2017 (10 d); 10/10/2017 (5 d); 29/01/2019 (5 d); 08/09/2019 (5 d); 15/09/2019 (5 d); 10/09/2020 (5 d); 17/08/2021 (10 d); 11/11/2023 (8 d); 30/04/2024 (14 d); 24/12/2025 (6 d)
- **A741 + A705 na falha:** 10/10/2017 (5 d); 26/09/2020 (8 d); 21/09/2023 (7 d); 11/11/2023 (8 d); 01/05/2024 (13 d); 16/08/2024 (5 d)

## Concordância dos dias quentes: A741 e A705

Nos 3262 dias em que as duas têm dado: 140 dias quentes nas duas, 68 só em A741, 17 só em A705 (kappa 0.75). Dias em onda: 34 nas duas, 9 só em A741, 4 só em A705.

## A741 sem preenchimento

Sem o preenchimento por A725, A741 tem 7 ondas em vez de 6. A referência (média das máximas do mês) muda um pouco quando os dias preenchidos entram na média, e dias perto do limiar mudam de lado:

- Onda de 19/09/2015 a 25/09/2015 (7 dias), só sem preenchimento. Limiar do mês: 35.76 °C sem e 35.83 °C com preenchimento. Dias que mudam: 21/09/2015 (35.8 °C).
