"""Testes da ponderação entre estações (clima/ponderar_estacoes.py) com dados INVENTADOS."""
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "clima"))
import ponderar_estacoes as pe  # noqa: E402

QUADRADO = [[[-48.6, -23.0], [-48.4, -23.0], [-48.4, -22.8], [-48.6, -22.8], [-48.6, -23.0]]]
EST = pd.DataFrame({"lat": [-22.9, -22.9], "lon": [-48.8, -48.2]}, index=["OESTE", "LESTE"])


def teste_ponto_no_poligono_e_area():
    gx, gy, _, _ = pe.grade(QUADRADO)
    lado_x, lado_y = 0.2 * 111.32 * np.cos(np.radians(-22.9)), 0.2 * 110.57
    assert abs(len(gx) - lado_x * lado_y) / (lado_x * lado_y) < 0.03


def teste_thiessen_simetrico_e_idw():
    gx, gy, lat0, lon0 = pe.grade(QUADRADO)
    sx, sy = pe.para_km(EST["lon"].values, EST["lat"].values, lat0, lon0)
    w = pe.pesos(gx, gy, np.asarray(sx), np.asarray(sy), "thiessen")
    assert abs(w[0] - 0.5) < 0.03 and abs(w.sum() - 1) < 1e-12
    wi = pe.pesos(gx, gy, np.asarray(sx), np.asarray(sy), "idw")
    assert abs(wi[0] - 0.5) < 0.02


def teste_anomalia_ignora_diferenca_fixa_e_troca_de_estacao():
    d = pd.date_range("2015-01-01", "2025-12-31")
    rng = np.random.default_rng(0)
    base = 28 + 3 * np.cos(2 * np.pi * d.dayofyear / 365) + rng.normal(0, 2, len(d))
    t = pd.DataFrame({"OESTE": base, "LESTE": base + 3.0}, index=d)      # mesma anomalia, 3 °C mais quente
    t.loc["2020-01-01":"2021-12-31", "OESTE"] = np.nan                    # falta numa estação
    for metodo in ("thiessen", "idw"):
        s, w, _ = pe.ponderar(t, EST, QUADRADO, metodo)
        anom_s = s["tmax"] - s["tmax"].groupby(s.index.month).transform("mean")
        anom_b = pd.Series(base, index=d) - pd.Series(base, index=d).groupby(d.month).transform("mean")
        assert (anom_s - anom_b).abs().max() < 0.1, metodo
        assert s.loc["2020-06-01", "n_estacoes"] == 1 and s.loc["2019-06-01", "n_estacoes"] == 2
