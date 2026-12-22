"""Confere as análises complementares de painel/analise.py contra implementações independentes:
scipy.stats.theilslopes (intervalo de Sen) e pymannkendall (Mann-Kendall sazonal com
dependência, Hirsch e Slack, 1984, e correções do teste anual para autocorrelação).

Não faz parte do pipeline: precisa de scipy e pymannkendall, que o painel não usa.
    pip install scipy pymannkendall
    python validacao/conferencia_independente.py > validacao/conferencia_independente.txt

Também grava validacao/mk_anual_corrigido.json com o p do Mann-Kendall anual sob cada correção
para autocorrelação. O painel mostra esses valores só como análise de sensibilidade (decisão 4
de documentacao/DECISOES_PENDENTES.md), porque com 11 anos as correções discordam muito.
"""
import json
import os
import sys

import numpy as np
import pymannkendall as pmk
from scipy import stats

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "painel"))
import analise as an  # noqa: E402

corrigido = {"origem": "pymannkendall " + pmk.__version__ + " (validacao/conferencia_independente.py)",
              "cenario": "série completa 2015-2025", "series": {}}
for serie in ("corrigida", "original"):
    corrigido["series"][serie] = {}
    d = an.carregar_serie(os.path.join(RAIZ, "dados", serie))
    t = an.totais_anuais(d)
    m = an.totais_mensais(d)
    print(f"=== Série {serie} (2015-2025) ===")
    for g in ("resp", "cardio", "diarreicas"):
        x = t[g].values.astype(float)
        ic = an.theil_sen_ic(x, t.index.values)
        sc = stats.theilslopes(x, t.index.values, 0.95)
        assert np.isclose(ic["inclinacao"], sc[0]) and np.isclose(ic["ic_inf"], sc[2]) \
            and np.isclose(ic["ic_sup"], sc[3]), (g, ic, sc)
        hs = an.mann_kendall_sazonal_dependencia(m[g])
        cs = pmk.correlated_seasonal_test(m[g].unstack("mes").values.flatten(), period=12)
        assert np.isclose(hs["S"], cs.s) and np.isclose(hs["var_S"], cs.var_s), (g, hs, cs)
        # pymannkendall não usa a correção de continuidade (S -/+ 1) neste teste; analise.py usa,
        # como no Mann-Kendall anual e no sazonal originais.
        p_sem_cc = 2 * stats.norm.sf(abs(hs["S"]) / np.sqrt(hs["var_S"]))
        assert np.isclose(p_sem_cc, cs.p), (p_sem_cc, cs.p)
        ss = pmk.seasonal_test(m[g].unstack("mes").values.flatten(), period=12)
        orig_saz = an.mann_kendall_sazonal(m[g])
        assert np.isclose(orig_saz["S"], ss.s)
        ac = an.autocorrelacao(x, (1,))
        print(f"{g}: Theil-Sen {ic['inclinacao']:.2f}/ano, IC95% Sen {ic['ic_inf']:.2f} a "
              f"{ic['ic_sup']:.2f} (scipy igual)")
        print(f"   r(ano, ano seguinte) Pearson {an.correlacao_anos_seguidos(x):.3f}; "
              f"autocorrelação lag 1 {ac[1]:.3f} (limite ±{ac['limite_95']:.3f})")
        print(f"   MK sazonal: p {orig_saz['p']:.3g}; com dependência (Hirsch-Slack) p {hs['p']:.4f} "
              f"(pymannkendall sem correção de continuidade: {cs.p:.4f}); var S {hs['var_S']:.0f} "
              f"vs {hs['var_S_independente']:.0f} supondo independência")
        r = {nome: f(x).p for nome, f in (("original", pmk.original_test),
                                          ("Hamed-Rao", pmk.hamed_rao_modification_test),
                                          ("Yue-Wang", pmk.yue_wang_modification_test),
                                          ("pré-branqueamento", pmk.pre_whitening_modification_test),
                                          ("sem tendência + pré-branq.", pmk.trend_free_pre_whitening_modification_test))}
        print("   MK anual, p por correção: " + "; ".join(f"{k} {v:.4f}" for k, v in r.items()))
        corrigido["series"][serie][g] = {
            "hamed_rao": round(float(r["Hamed-Rao"]), 4), "yue_wang": round(float(r["Yue-Wang"]), 4),
            "pre_branqueamento": round(float(r["pré-branqueamento"]), 4),
            "pre_branqueamento_sem_tendencia": round(float(r["sem tendência + pré-branq."]), 4)}
    print()
with open(os.path.join(RAIZ, "validacao", "mk_anual_corrigido.json"), "w", encoding="utf-8") as f:
    json.dump(corrigido, f, ensure_ascii=False, indent=1)
print("Todas as conferências passaram.")
