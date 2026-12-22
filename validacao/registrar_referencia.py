"""Registra os números da versão de referência do projeto, para comparar depois de mudanças.

Rode da raiz do repositório:
    python validacao/registrar_referencia.py --saida validacao/referencia_898008d.json

Grava: commit, SHA-256 dos arquivos de dados e do dados.json, totais por série e grupo,
Mann-Kendall anual e sazonal e o número de dias com contagem elevada que o painel mostrava.
Não altera nenhum dado.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "painel"))
import analise as an  # noqa: E402

GRUPOS = ["resp", "cardio", "diarreicas"]


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    a = ap.parse_args()
    try:
        commit = subprocess.run(["git", "-C", RAIZ, "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
    except Exception:
        commit = None
    ref = {"commit": commit, "arquivos": {}, "series": {}}
    for pasta in ("dados/original", "dados/corrigida", "docs"):
        for nome in sorted(os.listdir(os.path.join(RAIZ, pasta))):
            if nome.endswith((".csv", ".json")):
                ref["arquivos"][f"{pasta}/{nome}"] = sha256(os.path.join(RAIZ, pasta, nome))
    for serie in ("original", "corrigida"):
        d = an.carregar_serie(os.path.join(RAIZ, "dados", serie))
        anual = an.totais_anuais(d)
        mensal = an.totais_mensais(d)
        s = {"dias": len(d), "inicio": str(d.index[0].date()), "fim": str(d.index[-1].date()),
             "totais": {g: int(d[g].sum()) for g in GRUPOS},
             "anuais": {g: {int(k): int(v) for k, v in anual[g].items()} for g in GRUPOS},
             "mann_kendall_anual": {}, "mann_kendall_sazonal": {}, "dias_contagem_elevada": {}}
        for g in GRUPOS:
            mk = an.mann_kendall(anual[g].values, anual.index.values)
            s["mann_kendall_anual"][g] = {k: round(float(v), 6) for k, v in mk.items()}
            sz = an.mann_kendall_sazonal(mensal[g])
            s["mann_kendall_sazonal"][g] = {k: round(float(v), 6) for k, v in sz.items()}
            s["dias_contagem_elevada"][g] = int(an.dias_atipicos(d[g], 0.01)["atipico"].sum())
        ref["series"][serie] = s
    with open(a.saida, "w", encoding="utf-8") as f:
        json.dump(ref, f, ensure_ascii=False, indent=1)
    print(f"{a.saida} gravado (commit {commit})")


if __name__ == "__main__":
    main()
