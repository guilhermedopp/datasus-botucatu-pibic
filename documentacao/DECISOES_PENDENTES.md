# Decisões de método

Itens que mudam método, conclusões, escopo ou exposição de dados. Em 22/12/2026 o autor pediu que as
mais importantes fossem aplicadas; a palavra final continua sendo dele com a orientação. Todas foram
tomadas **depois de observar os dados**, numa revisão do método, e o artigo deve dizer isso.

## Adotadas em 22/12/2026

1. **Mann-Kendall sazonal com dependência (Hirsch e Slack, 1984) como teste sazonal principal.** O
   sazonal supondo meses independentes, do relatório final, aparece ao lado. Série corrigida: p das
   respiratórias 0,0094 (era 6,6 × 10⁻¹¹), cardiovasculares 0,088 (era 0,006).
2. **Ajuste de Holm nos 6 testes** da série completa (3 anuais e 3 sazonais com dependência) como análise
   **complementar**, por decisão do autor em 22/12/2026; o principal é o sazonal sem ajuste. Respiratórias sazonal 0,057; respiratórias anual 0,434; cardiovasculares sazonal 0,434;
   os demais 1. Com o Holm, nenhum teste fica abaixo de 0,05; sem ele, só o sazonal das respiratórias.
3. **Intervalo de confiança de Theil-Sen:** mantido o intervalo de Sen, com a ressalva de que supõe anos
   independentes e pode estar estreito demais (correlação de 0,58 entre anos seguidos; respiratórias
   −28,0 a +99,9 internações/ano). Bootstrap em blocos fica como melhoria futura; com 11 anos também é
   frágil.
4. **Correções do Mann-Kendall anual para autocorrelação** só como análise de sensibilidade (tabela no
   painel, `validacao/mk_anual_corrigido.json`), porque discordam muito com 11 anos (respiratórias:
   Hamed-Rao p 0,025; Yue-Wang 0,0005; pré-branqueamento 0,47).
6. **Dados diários por faixa etária:** a série diária pública (`dados/corrigida/internacoes_diario.csv`)
   passou a ter só o total de cada grupo; faixa etária e subgrupo ficam em
   `internacoes_mensal_detalhado.csv`. **O arquivo diário com faixa etária continua no histórico do git**
   (versões até `31ef47a`). Reescrever o histórico para apagá-lo é decisão do autor.
9. **Licenças:** MIT para o código e CC BY 4.0 para os dados derivados (`LICENSE-DADOS.md`). O DOI no
   Zenodo é criado pelo autor, ligando o GitHub ao Zenodo com a conta dele, antes da submissão.

## Mantidas como estão

5. **Dias com contagem elevada:** continuam como recurso visual do painel, sem entrar no artigo como
   achado. Respiratórias: 29 dias sinalizados contra 24,6 esperados ao acaso; cardiovasculares 38 contra
   25,2; diarreicas 5 contra 9,5. Um modelo com dia da semana e sobredispersão (binomial negativa) fica
   para a etapa do modelo preditivo.
7. **Taxas por 100 mil habitantes e conferência com o TabNet:** feitas em 22/12/2026
   (`dados/populacao/`, `validacao/comparacao_tabnet.md`). As taxas são descritivas; os testes continuam nas
   contagens. A COVID-19 fica coberta pela análise sem 2020–2021 e citada como limitação.
8. **Janela posterior de 12 meses:** medida em 22/12/2026 com `internacoes_defasagem.csv`. 45,3% das
   internações (13.091 de 28.922) estão em arquivo de mês posterior ao da internação: cardiovasculares
   55,2%, respiratórias 35,7%, diarreicas 30,8%. O maior atraso foi de 6 meses.
