# Validação

Números da versão de referência e conferências independentes.

- `comparacao_tabnet.md` e `.csv`: totais por grupo e ano contra o TabNet (22/12/2026).
- `registrar_referencia.py`: grava os totais, as estatísticas e os hashes de uma versão.
- `referencia_898008d.json`: estado do repositório no commit `898008d` (22/12/2026), antes da
  revisão científica e do redesign do painel. É a base de comparação das mudanças seguintes.

Estado dos testes nessa versão (22/12/2026, Python 3.13, pandas 3.0, numpy 2.5):

| Teste | Resultado |
|---|---|
| `python extrator/teste_extrator.py` | passou |
| `teste_funcoes()` de `painel/teste_painel.py` | passou |
| `teste_app()` de `painel/teste_painel.py` (Streamlit) | não rodado: Streamlit não estava instalado no ambiente da revisão |
