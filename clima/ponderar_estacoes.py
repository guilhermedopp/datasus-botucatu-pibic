"""Temperatura máxima de Botucatu ponderada entre várias estações do INMET (sensibilidade).

Dois pesos, calculados sobre o território do município (limite do IBGE em
dados/clima/limite_botucatu_ibge.geojson), numa grade de pontos a cada 1 km:
  thiessen  fração da área do município mais perto de cada estação (polígonos de Thiessen);
  idw       média, nos pontos do município, do inverso do quadrado da distância (normalizado).
Os pesos são recalculados a cada dia só com as estações que têm dado naquele dia, como se faz com
Thiessen quando falta uma estação.

O que se pondera são as anomalias, não a temperatura: cada estação vira "máxima do dia menos a
média das máximas daquele mês na própria estação (2015–2025)". Assim a diferença fixa entre
estações (altitude, relevo) não entra, e trocar de estação num dia sem dado não cria saltos. A
série gravada é a anomalia ponderada mais a média mensal ponderada com os pesos de todas as
estações, para ficar em °C. O critério de dia quente (máxima ≥ média do mês + 5 °C) depende só da
anomalia.

    python clima/ponderar_estacoes.py
Saídas: dados/clima/tmax_thiessen.csv, dados/clima/tmax_idw.csv (data, tmax, n_estacoes) e
validacao/comparacao_ponderada.md (pesos, ondas e RR acumulado de 0 a 7 dias).
"""
import json
import math
import os
import sys
from itertools import combinations

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PASTA = os.path.join(RAIZ, "dados", "clima")
PASSO_KM = 1.0
POTENCIA_IDW = 2


def ler_poligono(caminho):
    with open(caminho, encoding="utf-8") as f:
        g = json.load(f)
    geom = g["features"][0]["geometry"] if g.get("type") == "FeatureCollection" else g
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [p[0] for p in geom["coordinates"]]


def para_km(lon, lat, lat0, lon0):
    """Projeção equirretangular local (erro desprezível numa área de ~40 km)."""
    k = 111.32
    return (np.asarray(lon) - lon0) * k * math.cos(math.radians(lat0)), (np.asarray(lat) - lat0) * 110.57


def dentro(x, y, anel):
    """Ponto em polígono (regra par-ímpar), vetorizado."""
    xs, ys = np.asarray(anel)[:, 0], np.asarray(anel)[:, 1]
    res = np.zeros(len(x), bool)
    j = len(xs) - 1
    for i in range(len(xs)):
        cruza = ((ys[i] > y) != (ys[j] > y)) & (x < (xs[j] - xs[i]) * (y - ys[i]) / (ys[j] - ys[i] + 1e-300) + xs[i])
        res ^= cruza
        j = i
    return res


def grade(aneis, passo=PASSO_KM):
    todos = np.vstack([np.asarray(a) for a in aneis])
    lat0, lon0 = todos[:, 1].mean(), todos[:, 0].mean()
    aneis_km = [np.column_stack(para_km(np.asarray(a)[:, 0], np.asarray(a)[:, 1], lat0, lon0)) for a in aneis]
    tk = np.vstack(aneis_km)
    gx, gy = np.meshgrid(np.arange(tk[:, 0].min(), tk[:, 0].max(), passo) + passo / 2,
                         np.arange(tk[:, 1].min(), tk[:, 1].max(), passo) + passo / 2)
    gx, gy = gx.ravel(), gy.ravel()
    m = np.zeros(len(gx), bool)
    for a in aneis_km:
        m |= dentro(gx, gy, a)
    return gx[m], gy[m], lat0, lon0


def pesos(gx, gy, sx, sy, metodo):
    d = np.sqrt((gx[:, None] - sx[None, :]) ** 2 + (gy[:, None] - sy[None, :]) ** 2)
    if metodo == "thiessen":
        mais_perto = d.argmin(axis=1)
        return np.bincount(mais_perto, minlength=len(sx)) / len(gx)
    w = 1 / np.maximum(d, 1e-6) ** POTENCIA_IDW
    return (w / w.sum(axis=1, keepdims=True)).mean(axis=0)


def ponderar(tmax, estacoes, aneis, metodo, anos=(2015, 2025)):
    """tmax: DataFrame (data x código); estacoes: DataFrame com lat, lon por código."""
    cods = list(tmax.columns)
    gx, gy, lat0, lon0 = grade(aneis)
    sx, sy = para_km(estacoes.loc[cods, "lon"].values, estacoes.loc[cods, "lat"].values, lat0, lon0)
    sx, sy = np.asarray(sx), np.asarray(sy)
    per = tmax.loc[f"{anos[0]}-01-01":f"{anos[1]}-12-31"]
    clim = per.groupby(per.index.month).mean()                      # mês x estação
    anom = tmax - clim.reindex(tmax.index.month).set_index(tmax.index)
    w_todas = pesos(gx, gy, sx, sy, metodo)
    clim_pond = (clim * w_todas).sum(axis=1)
    cache = {}
    vals, n = [], []
    disp = anom.notna().values
    A = anom.values
    for k in range(len(anom)):
        ok = tuple(np.flatnonzero(disp[k]))
        if not ok:
            vals.append(np.nan)
            n.append(0)
            continue
        if ok not in cache:
            cache[ok] = pesos(gx, gy, sx[list(ok)], sy[list(ok)], metodo)
        vals.append(float(np.dot(cache[ok], A[k, list(ok)])))
        n.append(len(ok))
    a = pd.Series(vals, index=tmax.index)
    t = a + clim_pond.reindex(tmax.index.month).values
    return pd.DataFrame({"tmax": t.round(2), "n_estacoes": n}, index=tmax.index), dict(zip(cods, w_todas)), len(gx)


def main():
    sys.path.insert(0, os.path.join(RAIZ, "painel"))
    sys.path.insert(0, os.path.join(RAIZ, "validacao"))
    import analise as an
    import comparar_estacoes as ce
    tmax = pd.read_csv(os.path.join(PASTA, "tmax_estacoes_proximas.csv"), parse_dates=["data"], index_col="data")
    est = pd.read_csv(os.path.join(PASTA, "estacoes.csv"), index_col=0)
    aneis = ler_poligono(os.path.join(PASTA, "limite_botucatu_ibge.geojson"))
    internacoes = an.carregar_serie(os.path.join(RAIZ, "dados", "corrigida"))
    linhas, tab_pesos = [], []
    for metodo in ("thiessen", "idw"):
        s, w, npts = ponderar(tmax, est, aneis, metodo)
        s.index.name = "data"
        s.to_csv(os.path.join(PASTA, f"tmax_{metodo}.csv"), date_format="%Y-%m-%d", lineterminator="\n")
        tab_pesos.append((metodo, w))
        l, _ = ce.resumo(metodo, s["tmax"], internacoes)
        l["dias com 1+ estação"] = f"{(s.loc['2015':'2025', 'n_estacoes'] > 0).mean():.1%}"
        linhas.append(l)
    for c in ("A705",):
        l, _ = ce.resumo(c, tmax[c], internacoes)
        linhas.append(l)
    col = ["série", "cobertura", "ondas", "dias em onda"] + list(ce.DESF.values())
    out = ["# Temperatura ponderada entre estações (Thiessen e IDW)", "",
           f"Gerado por `clima/ponderar_estacoes.py`. Pesos sobre {npts} pontos (grade de 1 km) dentro do limite "
           "do município (IBGE). Pondera as anomalias de cada estação em relação à própria média mensal; "
           "pesos recalculados a cada dia com as estações disponíveis.", "",
           "## Pesos com todas as estações", "", "| estação | " + " | ".join(m for m, _ in tab_pesos) + " |",
           "|---|" + "---|" * len(tab_pesos)]
    for c in tmax.columns:
        out.append(f"| {c} {est.loc[c, 'estacao']} ({est.loc[c, 'dist_km']:.0f} km) | " +
                   " | ".join(f"{w[c]:.1%}" for _, w in tab_pesos) + " |")
    out += ["", "## Ondas e RR acumulado de 0 a 7 dias", "", "| " + " | ".join(col) + " |", "|" + "---|" * len(col)]
    out += ["| " + " | ".join(str(l[k]) for k in col) + " |" for l in linhas]
    out += ["", "## Datas das ondas", ""] + [f"- **{l['série']}:** {l['datas'] or 'nenhuma'}" for l in linhas]
    with open(os.path.join(RAIZ, "validacao", "comparacao_ponderada.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
