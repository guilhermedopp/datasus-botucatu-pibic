# CLAUDE.md

Orientações para o Claude Code neste repositório.

## O projeto

Pipeline do SIH/DATASUS que gera a série diária de internações de residentes de Botucatu/SP (IBGE 350750),
de 2015 a 2025, em três grupos: `resp` (J00–J99), `cardio` (I00–I99) e `diarreicas` (A00–A09). Analisa
sazonalidade, tendência e ondas de calor e publica um painel estático no GitHub Pages. Projeto PIBIC/CNPq
no INPE; o artigo é para o Journal of Health Informatics (ver `documentacao/JHI.md`).

Responda, documente e escreva mensagens de commit em português.

## Comandos (na raiz)

```
pip install -r requirements.txt
python -m pytest                       # testes/ e extrator/; rode antes de todo commit
python painel/gerar_dados_html.py      # regera docs/dados.json e docs/exportacoes/
python -m http.server -d docs 8000     # painel em http://localhost:8000
python extrator/versao_coleta.py       # depois de mudar arquivos de dados/corrigida/
```

Teste da página (Node) e demais passos: `documentacao/REPRODUCAO.md`.

O extrator baixa vários GB e leva horas. Não o rode sem pedido. Para medir só o atraso de processamento, há
a automação manual `.github/workflows/atraso-processamento.yml`. Com a janela de 2025 incompleta, ele para
com erro, a menos que receba `--aceitar-janela-incompleta`; use `--sufixo` para não sobrescrever a série.

## Onde fica cada coisa

- `extrator/`: baixa os arquivos RD, limpa e grava `dados/corrigida/`.
- `clima/`: temperatura do INMET, gravada em `dados/clima/`.
- `painel/`: `analise.py` (estatísticas), `ondas_calor.py`, `gerar_dados_html.py`.
- `docs/`: painel publicado. `index.html` e `assets/painel.js`, `painel.css` e `calculos.js` são editados à
  mão; `dados.json` e `exportacoes/` são gerados, não edite.
- `dados/corrigida/`: série principal. `dados/original/`: série antiga, só para comparação.
- `validacao/`: conferências e análises de sensibilidade, fora do painel.
- `documentacao/`: metodologia, limitações, dicionário e decisões.

## Regras dos dados

- **Nunca versione registros individuais.** `dados_brutos/`, `.dbc` e `.parquet` ficam fora do git. A série
  diária pública tem só o total por grupo; faixa etária e subgrupo, apenas por mês.
- **A data que vale é a da internação (`DT_INTER`), não a competência do arquivo.** 45,3% das internações
  estão em arquivo de mês posterior, por isso cada ano lê também os 12 meses seguintes.
- Não preencha nem invente dado que falta. Um dia sem registro é zero na série de internações; um dia sem
  temperatura fica sem dado.
- Os números de referência estão em `testes/teste_dados.py`. Se um teste falhar por mudança nos dados,
  investigue e registre no `CHANGELOG.md` antes de atualizar o valor.

## Decisões de método já tomadas

Não mude sem pedido; os motivos estão em `documentacao/DECISOES_PENDENTES.md` e
`documentacao/FALHA_ESTACAO_INMET.md`.

- Tendência: Mann-Kendall anual e sazonal (com dependência entre meses), Theil-Sen. O teste
  principal é o sazonal sem ajuste; o Holm nos 6 testes é complementar.
- Onda de calor: máxima pelo menos 5 °C acima da média mensal das máximas, por 5 dias seguidos ou mais.
- Temperatura: só a estação A705 Bauru, sem preenchimento. Outras estações, Thiessen e IDW são
  sensibilidade e não entram no painel.

## Como descrever os resultados

- São internações pelo SUS: não são pacientes, nem taxas, nem todas as internações do município.
- O aumento das respiratórias é um indício: p sazonal de 0,0094, ou 0,057 com Holm. Informe os dois.
- A relação entre ondas de calor e internações é inconclusiva. Não escreva que há efeito nem que não há.
- Os totais foram conferidos com o TabNet em 22/12/2026: 28.922 contra 28.949 (−27; 0,1%). A causa provável são
  internações em outros estados, mas isso não foi confirmado (`validacao/comparacao_tabnet.md`).
- As taxas por 100 mil (`dados/populacao/`) são brutas e só descritivas; os testes usam contagens.
- Só cite número que esteja nos dados ou saia do código.

## Ao mudar algo

1. Atualize a documentação afetada (`METODOLOGIA.md`, `LIMITACOES.md`, `DICIONARIO.md`) e o `CHANGELOG.md`.
2. Se mudou dados ou contas, regere o painel e confira o que mudou em `docs/dados.json`.
3. Rode os testes.
4. A `main` publica o painel no GitHub Pages: só faça push nela quando pedirem.
