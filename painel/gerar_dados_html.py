"""Gera docs/dados.json para o painel em HTML (docs/index.html, GitHub Pages).

Todas as contas ficam no Python (analise.py), para os números baterem com o artigo;
a página só desenha. Rode da raiz do repositório:
    python painel/gerar_dados_html.py
Usa dados/corrigida/ se tiver os CSVs do extrator novo; senão dados/original/.
"""
import argparse
import json
import math
import os
import sys
from datetime import datetime


def main():
    ap = argparse.ArgumentParser()
    aqui = os.path.dirname(os.path.abspath(__file__))
    raiz = os.path.dirname(aqui)
    corrigida = os.path.join(raiz, "dados", "corrigida")
    tem_corrigida = any(f.startswith("botucatu_") and f.endswith(".csv") for f in os.listdir(corrigida)) \
        if os.path.isdir(corrigida) else False
    ap.add_argument("--csv", default=corrigida if tem_corrigida else os.path.join(raiz, "dados", "original"),
                    help="pasta com botucatu_ANO.csv")
    ap.add_argument("--saida", default=os.path.join(raiz, "docs", "dados.json"))
    ap.add_argument("--serie", default="corrigida" if tem_corrigida else "original",
                    choices=["original", "corrigida"])
    ap.add_argument("--analise", default=aqui)
    a = ap.parse_args()
    sys.path.insert(0, a.analise)
    import analise as an

    d = an.carregar_serie(a.csv)
    if d.empty:
        raise SystemExit(f"Nenhum botucatu_ANO.csv em {a.csv}")
    grupos = ["resp", "cardio", "diarreicas"]
    anos = sorted(d.index.year.unique().tolist())
    mensal = an.totais_mensais(d)
    r = lambda x, n=3: None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)

    def estat(sub):
        anual = an.totais_anuais(sub)
        mens = an.totais_mensais(sub)
        perfil = an.perfil_sazonal(sub)
        out = {}
        for g in grupos:
            mk = an.mann_kendall(anual[g].values, anual.index.values)
            saz = an.mann_kendall_sazonal(mens[g])
            out[g] = {
                "anos": anual.index.tolist(),
                "mk": {"n": mk["n"], "tau": r(mk["tau"]), "p": r(mk["p"], 4), "z": r(mk["Z"]),
                       "theil_sen": r(mk["theil_sen"], 2), "intercepto": r(mk["intercepto"], 2)},
                "mk_sazonal": {"p": r(saz["p"], 4), "z": r(saz["Z"]), "theil_sen": r(saz["theil_sen"], 2)},
                "sazonal": {"media": [r(v) for v in perfil[(g, "media")]],
                            "min": [r(v) for v in perfil[(g, "min_anos")]],
                            "max": [r(v) for v in perfil[(g, "max_anos")]]},
                "sazonal_sem_zeros": [r(v) for v in an.perfil_sem_zeros(sub)[g]],
            }
        return out

    sem_covid = d[~d.index.year.isin(an.ANOS_COVID)]
    atipicos = {}
    for g in grupos:
        at = an.dias_atipicos(d[g], 0.01)
        at = at[at["atipico"]]
        atipicos[g] = [[i.strftime("%Y-%m-%d"), int(v), r(l, 2), int(k)]
                       for i, v, l, k in zip(at.index, at["valor"], at["lam"], at["limiar"])]

    saida = {
        "gerado_em": datetime.now().strftime("%Y-%m-%d"),
        "serie": a.serie,
        "fonte": "SIH/SUS (DATASUS), arquivos RD de SP; residentes de Botucatu/SP (MUNIC_RES 350750)",
        "inicio": d.index[0].strftime("%Y-%m-%d"),
        "fim": d.index[-1].strftime("%Y-%m-%d"),
        "anos": anos,
        "diario": {g: d[g].astype(int).tolist() for g in grupos},
        "mensal": {"meses": [f"{y}-{m:02d}" for y, m in mensal.index],
                   **{g: mensal[g].astype(int).tolist() for g in grupos}},
        "estatisticas": {"todos": estat(d), "sem_covid": estat(sem_covid)},
        "atipicos": atipicos,
        "alfa_atipico": 0.01,
    }
    with open(a.saida, "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{a.saida}: {os.path.getsize(a.saida) / 1024:.0f} KB, {len(d)} dias, "
          f"{int(d.sum().sum())} internações")


if __name__ == "__main__":
    main()
