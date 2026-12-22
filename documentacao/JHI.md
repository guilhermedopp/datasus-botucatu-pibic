# Uso no artigo (Journal of Health Informatics)

Orientações para associar o código, os dados e o painel ao Artigo Original no JHI/SBIS. Baseadas nas
instruções aos autores e no modelo do JHI lidos em 21/12/2026; confira a página da revista antes de
submeter, porque as normas podem mudar.

## O que o JHI pede que afeta este repositório

- Avaliação cega: nenhum nome de autor ou instituição no manuscrito submetido; o repositório aparece
  como "[repositório omitido para a avaliação cega]".
- Contribuição dos autores, agradecimentos e disponibilidade de dados são omitidos na submissão e
  entram na versão final.
- Declarações de conflito de interesses e de uso de inteligência artificial são obrigatórias desde a
  submissão.
- Sem material suplementar: código e dados devem estar num repositório com DOI.
- Software sem validação científica está fora do escopo da revista; por isso o artigo deve trazer a
  validação (comparação entre extratores, testes, conferência com o TabNet em `validacao/comparacao_tabnet.md`).

## Manuscrito independente do painel

Tudo o que o artigo afirma precisa estar no próprio texto, tabelas e figuras. O painel é recurso
complementar. As figuras podem ser feitas a partir dos CSV de `docs/exportacoes/` (mesmos números do
painel) e o fluxograma a partir de `docs/assets/fluxograma_pipeline.svg`.

## Submissão anonimizada

Não cite na versão de submissão:

- o endereço do painel (`guilhermedopp.github.io/...`) nem do repositório (`github.com/guilhermedopp/...`),
  que contêm o usuário do GitHub;
- o nome do projeto PIBIC, INPE, UNESP, EcoSUS ou das orientadoras no corpo do texto;
- arquivos com nome de pessoa (por exemplo `materiais/Relatorio_Parcial_*.docx`).

Se os avaliadores precisarem ver o código, a opção usual é um pacote anonimizado (sem `LICENSE`,
`CITATION.cff`, `materiais/` e com os endereços trocados) enviado pelo sistema da revista, se ela
aceitar; o JHI não prevê material suplementar, então confirme com a revista antes.

## Disponibilidade de dados e materiais (versão final)

Modelo de texto, a ajustar quando houver DOI:

> O código do pipeline, os dados agregados por dia, os resultados
> estatísticos e o painel estão disponíveis em [repositório com DOI], versão [x], sob licença
> MIT (código) e CC BY 4.0 (dados). Os microdados do SIH/SUS são públicos e podem ser obtidos no DATASUS. O painel
> interativo está em https://guilhermedopp.github.io/datasus-botucatu-pibic/ (versão de dados
> coleta-2026-12-22).

## Como citar o painel na versão final

Cite a versão arquivada (DOI), não só o endereço do GitHub Pages, que muda a cada publicação. Use o
`CITATION.cff` como base. O DOI ainda não existe: depende de você criar o depósito (por exemplo no
Zenodo, ligado ao GitHub) depois de aprovar a versão.

## Pacote para depósito

```
python ferramentas/empacotar_arquivo.py
```

Gera `dist/datasus-botucatu-pibic-<versao>.zip` só com arquivos versionados no git, sem `materiais/`
(materiais de terceiros: guia do Ministério da Saúde, planilha do Atlas, modelo do JHI e relatório
parcial), com um `MANIFEST.sha256`. Não publica nada.

## Uso de inteligência artificial (rascunho para a declaração)

A declaração é dos autores. Fatos que este repositório registra:

- Partes do código (extrator corrigido, análises, painel, testes) e da documentação foram escritas com
  ajuda de um assistente de IA (Claude, da Anthropic); os commits feitos com essa ajuda têm a linha
  `Co-Authored-By: Claude` no histórico do git.
- As estatísticas complementares foram conferidas contra bibliotecas independentes (scipy,
  pymannkendall) e os totais, contra a série original e o resumo do extrator.
- Informe na declaração a ferramenta, a versão usada, as tarefas e como os resultados foram verificados
  pelos autores.
