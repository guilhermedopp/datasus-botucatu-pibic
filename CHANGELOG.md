# Registro de alterações

## 2026-12-22 · Versões fixas

- `requirements.txt` fixa as versões das bibliotecas, inclusive as do extrator, registradas na segunda coleta.
  Instaladas num ambiente limpo, os testes passam e as saídas publicadas não mudam.
- `documentacao/AMBIENTE.md` e a automação do atraso de processamento usam as mesmas versões.

## 2026-12-22 · TabNet, taxas por 100 mil e Holm complementar

- Conferência com o TabNet (`validacao/comparacao_tabnet.md`): 28.922 contra 28.949 (−27; 0,1%).
- `dados/populacao/`: população do IBGE e taxas brutas por 100 mil, só descritivas.
- O ajuste de Holm passa a ser análise complementar, por decisão do autor; o teste principal é o sazonal com
  dependência, sem ajuste. Nenhum valor muda, só os rótulos do painel e a documentação.
- Fluxograma do README com a conferência com o TabNet na etapa de verificação.
- Dois testes novos em `testes/teste_dados.py` (TabNet e taxas).

## 2026-12-22 · Atraso de processamento e CLAUDE.md

- `dados/corrigida/internacoes_defasagem.csv`: internações por grupo, ano e meses entre a internação e a
  competência do arquivo. 45,3% (13.091 de 28.922) estão em arquivo de mês posterior: cardiovasculares
  55,2%, respiratórias 35,7%, diarreicas 30,8%; maior atraso de 6 meses. Totais por grupo e ano iguais
  aos da coleta de referência (novo teste em `testes/teste_dados.py`).
- `coleta_versao.json` inclui o SHA-256 do arquivo novo. Séries, estatísticas e painel não mudam.
- `CLAUDE.md`: orientações para usar o Claude Code neste repositório.
- `documentacao/figuras/fluxo_completo.png` (README): a caixa da temperatura diz que os 135 dias sem dado
  de Bauru não são preenchidos, como na decisão da orientação.

## 2026-12-22 · Ondas de calor só com a estação de Bauru

Decisão da orientação: usar só os dados da estação A705 Bauru.

- `dados/clima/temperatura_diaria.csv` sem os 37 dias (2015–2025) que tinham sido preenchidos por Barra
  Bonita: 135 dias sem dado. As ondas (6, 46 dias) e o RR acumulado não mudam; o painel deixa de citar
  outra estação. `clima/baixar_inmet.py` não preenche mais por padrão (`--preencher` liga).
- Comparação entre estações e séries ponderadas por Thiessen e inverso da distância ficam no
  repositório (`validacao/`, `clima/ponderar_estacoes.py`) como sensibilidade, fora do painel.

## 2026-12-22 · Temperatura ponderada entre estações (Thiessen e IDW), branch thiessen

- `clima/ponderar_estacoes.py`: anomalias de temperatura máxima ponderadas por polígonos de Thiessen e
  por inverso da distância sobre o limite do município (IBGE), com pesos refeitos a cada dia conforme
  as estações disponíveis; `validacao/comparacao_ponderada.md` com pesos, ondas e RR acumulado.
- `dados/clima/limite_botucatu_ibge.geojson`: limite do município (IBGE, API de malhas v3).
- `clima/baixar_inmet.py`: `estacoes.csv` passa a ter a altitude de cada estação (na próxima execução).

## 2026-12-22 · Painel: interação, movimento e acessibilidade

Só a página muda: dados, estatísticas e exportações são os mesmos. Nenhuma biblioteca nova.

- **Geral:** os gráficos são atualizados sem recriação (séries com id estável), então só o que mudou é
  animado (500 ms na entrada, 280 ms nas atualizações). Troca de abas com a View Transitions API, com troca
  direta quando o navegador não tem suporte. Com movimento reduzido, tudo é desligado, também se a
  preferência mudar com a página aberta. Valores aparecem de imediato, sem contadores.
- **Calendário:** a data sob o cursor é realçada nos três calendários; transição curta ao mudar dia, mês ou ano.
- **Sazonalidade:** seletor de estação, que destaca a estação em todos os gráficos da aba e entra no endereço.
- **Tendências:** controle da reta de Theil-Sen e explicação de cada estatística por cursor, toque ou teclado.
- **Ondas de calor:** navegação entre as ondas, pela barra ou pela tabela, com aproximação do período; barra
  de zoom no gráfico do ano.
- **Dados e método:** o índice marca o bloco em leitura; etapas do pipeline e definições em blocos expansíveis.
- **Correções:** clicar em qualquer ponto da página não fixa mais o tema (saía do automático sem o usuário
  pedir) nem redesenha todos os gráficos; a rolagem da página não para mais sobre os gráficos com zoom; as barras de mínimo e máximo
  do perfil sazonal não são mais cortadas no topo (o máximo do outono das respiratórias, 7,16, ficava fora do
  eixo); no celular, a aba ativa aparece na tela e os botões dos cartões não se sobrepõem.

## 2026-12-22 · Barra Bonita com 6 ondas na comparação entre estações

- `validacao/comparar_estacoes.py`: a linha de Barra Bonita (A741) usa a série com os dias sem dado
  preenchidos por Avaré, como o `clima/baixar_inmet.py` a monta: 6 ondas, o número usado no artigo. Uma
  nota mostra que, sem o preenchimento, a onda de 19 a 25/09/2015 aparece porque o dia 21/09 (35,8 °C)
  fica entre os dois limiares (35,76 e 35,83 °C).
- `FALHA_ESTACAO_INMET.md`: registra a decisão e corrige o RR respiratório de Barra Bonita para 1,13
  (0,87–1,47); o 1,14 vinha de arredondar duas vezes o valor 1,1346.

## 2026-12-22 · Ondas de calor

Sugestão da orientação: identificar as ondas de calor de Botucatu pelo critério do INMET e ver a
relação com as internações cardiorrespiratórias, com defasagem.

- `clima/baixar_inmet.py`: temperatura máxima diária do INMET (A705 Bauru por padrão, porque a mais
  próxima, A741 Barra Bonita, não tem dado de mai/2020 a abr/2022; preenchimento com a mais próxima
  depois da principal, ou arquivo do BDMEP), com download que se identifica como navegador e confere
  o tamanho de cada zip; com versão e SHA-256.
- `painel/ondas_calor.py`: dias quentes, ondas (5 dias ou mais) e episódios curtos; quasi-Poisson com
  defasagens de 0 a 7 dias, estratos de ano e mês e dia da semana; observado e esperado por onda.
- `dados.json` passa à versão 5 do esquema (chave `calor`); três exportações novas quando há temperatura.
- Painel: aba Ondas de calor (faixa diária de 2015 a 2025, ano com temperatura e internações, episódios
  por ano, tabela das ondas, razão de taxas por defasagem, método e limitações). Sem temperatura, a aba
  explica como gerar os dados.
- Testes com temperatura inventada (`testes/clima_sintetico.py`), conferência do modelo contra o
  statsmodels e teste da aba na página.
- Corrigido o link do GitHub no rodapé da página.

## 2026-12-22 · Série única e estações do ano (pedido da orientação)

- O painel e as exportações mostram só a série do extrator corrigido; sai o seletor de série. A
  comparação com o extrator do relatório final passou para Dados e método (Correção do extrator).
- A aba Sazonalidade passa de meses para estações do ano, com as datas do relatório final (verão
  21/12–19/03, outono 20/03–20/06, inverno 21/06–21/09, primavera 22/09–20/12), por ano civil.
- `dados.json` na versão 4 do esquema (sem `series.original`; `estacoes` no lugar de `sazonal`);
  CSVs sem a coluna `serie`; `sazonalidade.csv` por estação.

## 2026-12-22 · Decisões de método

Decididas com o autor depois da revisão, e aplicadas depois de observar os dados
(`documentacao/DECISOES_PENDENTES.md`).

- Análise principal de tendência: Mann-Kendall anual com Theil-Sen e IC de Sen (com a ressalva sobre
  autocorrelação), Mann-Kendall sazonal com dependência entre meses (Hirsch e Slack, 1984) e ajuste de
  Holm nos 6 testes da série completa. O sazonal supondo meses independentes, do relatório final,
  aparece ao lado. Com o Holm, o p sazonal das respiratórias passa de 0,0094 para 0,057.
- Mann-Kendall anual com correções para autocorrelação só como sensibilidade (tabela no painel).
- `dados.json` passa à versão 3 do esquema; `estatisticas.csv` tem `tipo` = principal ou relatório
  final e a coluna `p_holm`.
- Série diária pública só com o total de cada grupo; faixa etária e subgrupo em
  `internacoes_mensal_detalhado.csv`.
- Licenças: MIT para o código, CC BY 4.0 para os dados derivados.

## 2026-12-22 · Redesign do painel

Sem mudança nos dados nem nas estatísticas (dados.json ganhou só a quantidade de arquivos RD e a
lista de ausentes).

- Página reorganizada em `docs/index.html`, `docs/assets/painel.css`, `painel.js` e `calculos.js`
  (somas e médias de período, testadas contra o Python). ECharts e fontes hospedados localmente.
- Cabeçalho compacto, tema claro, escuro ou automático, navegação fixa com indicador da aba, estado
  completo na URL e botão para copiar o link da visualização.
- Filtros: doenças, ano inicial e final com validação, atalhos de período, série, sensibilidade sem
  2020–2021, filtros ativos e restauração; recolhidos no celular.
- Cartões clicáveis (mostram só o grupo; elevação de 2 px, sem zoom); tendência em bloco separado com
  o cenário do teste.
- Gráficos: marcadores por doença além da cor, destaque da série sob o cursor, zoom com Ctrl + rolagem e
  restauração, ampliação em tela cheia, exportação PNG e SVG com título, fonte, período e versão;
  clique num mês ou ano abre o calendário; escala própria ou comum nos anuais.
- Calendário: navegação por ano, mês e data, dia selecionado sincronizado entre os grupos, grade do mês
  navegável pelo teclado (também no celular), gráfico diário, rampas do tema escuro corrigidas.
- Sazonalidade calculada para o período selecionado, com anos dos extremos, mapa de calor com destaque
  de linha e coluna e contraste automático dos números, comparação com e sem zeros em gráficos.
- Tendências em cartões com inclinação, IC e testes; tabelas principal, complementar e de
  sensibilidade; glossário.
- Dados e método em blocos com índice, exportações, fluxograma, reprodutibilidade, referências e
  citação com cópia.
- Acessibilidade: descrições textuais dos gráficos atualizadas com os filtros, tabelas alternativas,
  foco visível, navegação por teclado, avisos para leitores de tela, movimento reduzido; contraste
  conferido em `validacao/contraste.py`. Animações de 550 ms só no primeiro carregamento.
- Ajustes depois da conferência no ar: cabeçalho mais baixo, contorno do dia selecionado no
  calendário com a cor do texto (visível sobre o azul escuro) e eixo começando em "0" em vez de "0,00".

## 2026-12-22 · Revisão científica e de reprodutibilidade

Versão de dados: coleta-2026-12-22 (sem nova coleta). Referência anterior: commit `898008d`.

### Dados e extrator
- Versão da coleta registrada em `dados/corrigida/coleta_versao.json` (142 arquivos RD, competências
  2015-01 a 2026-10; ausentes RDSP2611 e RDSP2612; 2025 com 10 de 12 meses de janela posterior).
- Extrator registra competência, SHA-256 e data no FTP de cada arquivo, cobertura da janela posterior e
  para quando a janela fica incompleta (a menos de `--aceitar-janela-incompleta`). Nova saída
  `internacoes_defasagem.csv`.
- **Nenhum número da série corrigida mudou.** Totais conferidos: 14.291 / 14.254 / 377.

### Análises
- Mantidas sem alteração as análises do relatório final (perfil sazonal, Mann-Kendall anual e sazonal,
  Theil-Sen, dias com contagem elevada por Poisson).
- Acrescentadas como **complementares**: autocorrelação, Mann-Kendall sazonal com dependência
  (Hirsch e Slack, 1984), intervalos de Sen, ajuste de Holm, diagnóstico das sinalizações de Poisson e
  sensibilidade sem 2020–2021, sem 2025 e com a série original. Conferidas contra scipy e pymannkendall.

### Painel e exportações
- `dados.json` versão 2 com as duas séries, três cenários e análises complementares; geração
  determinística (sem data de geração).
- Exportações em CSV (`docs/exportacoes/`).
- Cabeçalho com título neutro, versão e data da coleta e resultado descritivo separado; seção de
  comparação entre extratores; seletor de série funcional; notas de 2025 e de 2020–2021; dias com
  contagem elevada desligados por padrão e com detalhes; tendências com análise principal,
  complementar e de sensibilidade separadas e sem cores de significância; fluxograma do pipeline.

### Testes e documentação
- `testes/teste_dados.py` (14 testes), testes do extrator para janela e defasagem, `testes/teste_pagina.js`.
- `documentacao/` (metodologia, limitações, dicionário, reprodução, ambiente, licenças, JHI, decisões
  pendentes), `CITATION.cff`, `ferramentas/empacotar_arquivo.py`.

## 2026-12-22 · `0992881` e `898008d`
- Série corrigida adicionada (coleta de 22/12/2026) e usada no painel em HTML.

## 2026-12-21 · `5de90c6`
- Repositório reorganizado (extrator novo, dados/original, painel/, docs/). Estado anterior na branch
  `antes-da-organizacao`.

## 2026-12-17 · `584d8cf`
- Versão do relatório final: extrator original, dados diários 2015–2025, painel estático.
