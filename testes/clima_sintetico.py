"""Temperatura diária INVENTADA, só para testar o código das ondas de calor e a página.

Nunca grave estes valores em dados/clima/: não são medições. Gera um ciclo anual parecido com o
de Botucatu (máximas de ~23 °C no inverno a ~29 °C no verão), ruído, alguns dias sem dado e
ondas de calor colocadas em datas conhecidas (ONDAS)."""
import os

import numpy as np
import pandas as pd

ONDAS = [("2015-10-12", 6), ("2019-09-24", 5), ("2020-10-01", 8), ("2023-09-20", 7),
         ("2023-11-11", 6), ("2024-08-20", 5)]
CURTOS = [("2016-02-03", 2), ("2018-12-27", 3), ("2021-08-15", 4)]
SEM_DADO = ["2017-03-05", "2017-03-06", "2022-07-01"]


def temperatura(semente=7):
    rng = np.random.default_rng(semente)
    d = pd.date_range("2014-01-01", "2025-12-31", freq="D")
    clim = 26.0 + 2.6 * np.cos(2 * np.pi * (d.dayofyear - 20) / 365.25)
    t = pd.Series(clim + np.clip(rng.normal(0, 1.4, len(d)), -3.5, 3.5), index=d)
    for ini, n in ONDAS + CURTOS:
        i = pd.Timestamp(ini)
        t.loc[i:i + pd.Timedelta(days=n - 1)] += 9.5
    t = t.round(1)
    fonte = pd.Series("principal", index=d)
    fonte.loc[pd.to_datetime(["2016-06-10", "2019-01-15"])] = "preenchida"
    t.loc[pd.to_datetime(SEM_DADO)] = np.nan
    fonte.loc[pd.to_datetime(SEM_DADO)] = "sem_dado"
    return pd.DataFrame({"tmax": t, "tmin": (t - 11).round(1), "horas_validas": 24,
                         "fonte_tmax": fonte, "estacao": "TESTE"}, index=pd.Index(d, name="data"))


def montar_raiz(raiz_repo, destino, semente=7):
    """Cria em `destino` uma raiz com os dados reais de internação (links) e o clima inventado."""
    os.makedirs(os.path.join(destino, "dados", "clima"), exist_ok=True)
    for sub in ("original", "corrigida"):
        alvo = os.path.join(destino, "dados", sub)
        if not os.path.exists(alvo):
            os.symlink(os.path.join(raiz_repo, "dados", sub), alvo)
    if not os.path.exists(os.path.join(destino, "validacao")):
        os.symlink(os.path.join(raiz_repo, "validacao"), os.path.join(destino, "validacao"))
    temperatura(semente).to_csv(os.path.join(destino, "dados", "clima", "temperatura_diaria.csv"),
                                date_format="%Y-%m-%d", float_format="%.1f")
    with open(os.path.join(destino, "dados", "clima", "clima_versao.json"), "w", encoding="utf-8") as f:
        f.write('{"origem": "DADOS INVENTADOS PARA TESTE", "estacao": {"codigo": "TESTE", '
                '"nome": "Estação de teste", "dist_km": 0}, "preenchimento": {"estacao": "TESTE2", '
                '"nome": "Outra estação de teste", "dist_km": 30}}')
    return destino


if __name__ == "__main__":
    import sys
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(montar_raiz(raiz, sys.argv[1]))
