# Decisões pendentes da orientação científica

Itens que mudam método, conclusões, escopo ou exposição de dados. Nada aqui foi adotado como análise
principal; o painel e as exportações mostram as alternativas separadas e identificadas.

1. **Mann-Kendall sazonal com dependência (Hirsch e Slack, 1984) como análise principal?** Na série
   corrigida, o p das respiratórias passa de 6,6 × 10⁻¹¹ para 0,009 e o das cardiovasculares de 0,006
   para 0,088. A variância de S com dependência é 6,3 vezes a supondo independência nas respiratórias.
2. **Ajuste de Holm para os 6 testes principais?** Respiratórias sazonal 3,9 × 10⁻¹⁰; cardiovasculares
   sazonal 0,030; respiratórias anual 0,347; os demais 1.
3. **Intervalo de confiança de Theil-Sen.** O método de Sen supõe independência; com correlação de 0,58
   entre anos seguidos (respiratórias e cardiovasculares) pode estar estreito demais (respiratórias
   −28,0 a +99,9 internações/ano). Alternativas (bootstrap em blocos, ajuste pela autocorrelação) não
   foram implementadas.
4. **Correções do Mann-Kendall anual para autocorrelação.** Com 11 anos, as correções disponíveis
   discordam muito (respiratórias: Hamed-Rao p 0,025; Yue-Wang 0,0005; pré-branqueamento 0,47;
   `validacao/conferencia_independente.txt`). Não foram levadas ao painel.
5. **Modelo dos dias com contagem elevada.** A alternativa com dia da semana e sobredispersão (por
   exemplo binomial negativa) não foi implementada. Respiratórias: 29 dias sinalizados contra 24,6
   esperados ao acaso; cardiovasculares 38 contra 25,2; diarreicas 5 contra 9,5.
6. **Dados diários por faixa etária.** `dados/corrigida/internacoes_diario.csv`, já público no
   repositório, traz contagens diárias por faixa etária (células pequenas, como diarreicas em menores de 5
   anos num dia). As exportações novas do painel não incluem faixa etária. Decidir se o arquivo diário
   por faixa continua público ou passa a ser mensal.
7. **Taxas por 100 mil habitantes**, comparação com o TabNet e análises específicas de COVID-19:
   preparadas como expansões futuras, sem fonte de população validada nesta versão.
8. **Janela posterior de 12 meses.** É o parâmetro do extrator; validá-lo depende da saída
   `internacoes_defasagem.csv`, que só existe a partir da próxima coleta.
9. **Licença dos dados derivados** e criação do DOI (Zenodo) para o depósito.
