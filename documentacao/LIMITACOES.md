# Limitações

1. **Registros, não pacientes.** A unidade é a AIH após retirar continuações de longa permanência e AIHs
   repetidas. Reinternações da mesma pessoa contam mais de uma vez.
2. **Contagens absolutas.** Os testes usam contagens. As taxas por 100 mil (`dados/populacao/`) são brutas, sem
   padronização por idade, e juntam estimativas anteriores ao Censo 2022 com valores posteriores: a população
   cai de 149.718 em 2021 para 145.155 em 2022, o que pode inflar um pouco o aumento entre os períodos. Para
   2023, sem estimativa publicada, usa-se a média de 2022 e 2024.
3. **Cobertura geográfica.** Só os arquivos RD de São Paulo foram lidos: residentes de Botucatu
   internados em outros estados não entram.
4. **Só SUS.** Internações na saúde suplementar ou particulares não estão no SIH.
5. **Diagnóstico principal.** Diagnósticos secundários não são usados. Internações por COVID-19 com
   códigos fora de J00–J99 (B34.2, U07.1 e outros) não entram nas respiratórias; isso afeta a
   interpretação de 2020–2021.
6. **Revisão dos registros recentes.** Os registros chegam ao SIH ao longo dos meses seguintes à
   internação. A série corrigida lê 12 meses de arquivos posteriores; 2025 teve 10 (coleta até a
   competência 2026-10) e pode receber mais registros. O maior atraso observado foi de
   6 meses (`dados/corrigida/internacoes_defasagem.csv`), o que sugere que a janela basta e que 2025 deve
   mudar pouco; um atraso maior que a janela não seria visto.
7. **Dias com zero.** Um zero é um dia sem registro na base. A extração para com erro se faltar um
   arquivo do período, o que separa dia sem registro de falha de extração; não distingue registro que
   nunca foi enviado ao SIH.
8. **Testes de tendência.** Com 11 anos, o Mann-Kendall anual tem pouco poder. Os testes supõem
   independência; há autocorrelação positiva entre anos seguidos nas respiratórias e cardiovasculares
   (≈0,58) e entre meses seguidos. O teste sazonal principal leva em conta a dependência entre meses,
   mas o intervalo de Sen dos totais anuais supõe anos independentes e pode ficar estreito demais. As
   correções do teste anual para autocorrelação discordam muito com 11 anos e ficam só como sensibilidade.
   A escolha da análise principal (teste com dependência) e da complementar (Holm) foi feita depois de observar os dados.
9. **Dias com contagem elevada.** O modelo de Poisson com a média do mês não considera dia da semana,
   sobredispersão nem dependência entre dias; com milhares de dias testados, parte das sinalizações é
   esperada só pelo acaso. Não identifica surtos.
10. **Comparação com o TabNet.** Em 22/12/2026, 28.922 internações contra 28.949 (27 a menos; 0,1%). A causa
    provável, não confirmada registro a registro, são internações em outros estados. Ver
    [comparacao_tabnet.md](../validacao/comparacao_tabnet.md).
11. **Duplicatas.** A remoção de AIH repetida usa só `N_AIH`; não houve registros repetidos na coleta de
    referência.
12. **Ondas de calor.** A definição usa só a temperatura máxima de uma estação: umidade, temperatura
    mínima (noites quentes), vento, radiação, poluição e queimadas não entram, e a estação pode estar a
    dezenas de quilômetros do município. A referência (média do próprio período ou normal 1991–2020) muda
    o número de ondas. Com poucas ondas, a análise com defasagem tem pouco poder; as internações não têm
    faixa etária na série diária, e idosos e crianças, os mais sensíveis ao calor, não são analisados à
    parte. É um estudo ecológico de série temporal: mostra associação, não causa. A estação usada
    (A705 Bauru) fica a 83,9 km, e 135 dias de 2015–2025 não têm dado. A mais próxima (A741 Barra Bonita,
    47,5 km) não tem dado de 25/05/2020 a 26/04/2022. Ver [FALHA_ESTACAO_INMET.md](FALHA_ESTACAO_INMET.md).
