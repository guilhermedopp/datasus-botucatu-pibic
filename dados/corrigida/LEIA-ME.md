# Série corrigida

Saída do extrator corrigido (`python extrator/extrator.py`), coleta de 22/12/2026 (versão
`coleta-2026-12-22`). É a série principal do painel e do artigo.

- `botucatu_2015.csv` … `botucatu_2025.csv`: mesmo formato da série original (só dias com internação).
- `internacoes_diario.csv`: série diária com zeros, por grupo, faixa etária e subgrupo.
- `internacoes_resumo_anual.csv`: totais anuais e diferença para o relatório final.
- `internacoes_coleta.json`: registro da coleta (arquivos lidos, ausentes, registros em cada etapa).
- `coleta_versao.json`: versão congelada da coleta, cobertura da janela posterior e SHA-256 dos arquivos
  de dados (`python extrator/versao_coleta.py`).

Colunas em `documentacao/DICIONARIO.md`.
