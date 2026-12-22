# Registro de alterações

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
