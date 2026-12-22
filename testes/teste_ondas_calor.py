"""Testes das ondas de calor (painel/ondas_calor.py) com temperatura INVENTADA.

Os valores de temperatura daqui não são medições: servem só para conferir o código.
    python -m pytest testes/teste_ondas_calor.py
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "painel"))
sys.path.insert(0, os.path.join(RAIZ, "testes"))
import clima_sintetico as cs  # noqa: E402
import ondas_calor as oc  # noqa: E402

REF = pd.Series([30.0] * 12, index=range(1, 13))


def serie(valores, inicio="2020-01-01"):
    return pd.Series(valores, index=pd.date_range(inicio, periods=len(valores), freq="D"), dtype=float)


def teste_niveis_sem_sobreposicao():
    assert [oc.nivel(n) for n in range(1, 9)] == [None, "amarelo", "laranja", "laranja", "vermelho",
                                                   "vermelho", "vermelho", "vermelho"]


def teste_limiar_inclui_igualdade_e_sequencias():
    t = serie([35, 35, 30, 35.0, 35, 35, 34.9, 36, 36, 36, 36, 36, 30])
    ep = oc.episodios(t, REF)
    assert list(ep["dias"]) == [2, 3, 5]
    assert list(ep["nivel"]) == ["amarelo", "laranja", "vermelho"]
    assert ep.iloc[2]["inicio"] == pd.Timestamp("2020-01-08") and ep.iloc[2]["fim"] == pd.Timestamp("2020-01-12")
    assert math.isclose(ep.iloc[2]["excesso_max"], 6.0)


def teste_dia_sem_dado_interrompe():
    t = serie([36, 36, 36, np.nan, 36, 36, 36])
    ep = oc.episodios(t, REF)
    assert list(ep["dias"]) == [3, 3]


def teste_referencia_muda_na_virada_do_mes():
    ref = pd.Series([30.0] * 12, index=range(1, 13))
    ref[2] = 20.0                                   # fevereiro com média menor
    t = serie([33] * 6, inicio="2021-01-29")        # 29/01 a 03/02
    ep = oc.episodios(t, ref, min_dias=1)
    assert len(ep) == 1 and ep.iloc[0]["inicio"] == pd.Timestamp("2021-02-01") and ep.iloc[0]["dias"] == 3


def teste_referencia_normal_e_periodo():
    t = cs.temperatura()["tmax"]
    ref, modo = oc.referencia_mensal(t)
    assert modo == "periodo" and len(ref) == 12
    jan = t.loc["2015":"2025"]
    assert math.isclose(ref[1], jan[jan.index.month == 1].mean())
    normal = pd.Series(np.arange(20, 32, dtype=float), index=range(1, 13))
    ref2, modo2 = oc.referencia_mensal(t, normal)
    assert modo2 == "normal" and ref2[12] == 31.0
    with pytest.raises(ValueError):
        oc.referencia_mensal(t, normal.drop(5))


def teste_ondas_inventadas_encontradas():
    t = cs.temperatura()["tmax"]
    ref, _ = oc.referencia_mensal(t)
    ep = oc.episodios(t, ref)
    ondas = ep[ep["dias"] >= 5]
    assert [(e.strftime("%Y-%m-%d"), n) for e, n in zip(ondas["inicio"], ondas["dias"])] == cs.ONDAS
    curtos = ep[ep["dias"] < 5]
    assert [(e.strftime("%Y-%m-%d"), n) for e, n in zip(curtos["inicio"], curtos["dias"])] == cs.CURTOS


def teste_glm_recupera_efeito_conhecido():
    rng = np.random.default_rng(3)
    d = pd.date_range("2015-01-01", "2025-12-31")
    e = np.zeros(len(d))
    for k in range(0, len(d) - 10, 97):
        e[k:k + 5] = 1
    mu = np.exp(1.3 + 0.25 * np.cos(2 * np.pi * d.dayofyear / 365) + 0.1 * (d.dayofweek < 5))
    efeito = np.zeros(len(d))
    for lag, b in enumerate([0.25, 0.15, 0.0]):
        efeito[lag:] += b * e[:len(d) - lag]
    y = rng.poisson(mu * np.exp(efeito))
    r = oc.defasagem(d, e, y, defasagem_max=4)
    assert r["lags"][0]["inf"] < math.exp(0.25) < r["lags"][0]["sup"]
    assert r["acumulado"]["inf"] < math.exp(0.40) < r["acumulado"]["sup"]
    assert r["acumulado"]["p"] < 0.001
    assert 0.8 < r["dispersao"] < 1.25


def teste_glm_igual_ao_statsmodels():
    sm = pytest.importorskip("statsmodels.api")
    rng = np.random.default_rng(5)
    d = pd.date_range("2018-01-01", "2020-12-31")
    e = (rng.random(len(d)) < 0.03).astype(float)
    y = rng.negative_binomial(5, 5 / (5 + 4.0), len(d))   # sobredispersa
    yv, X, _, _ = oc.matriz_defasagem(d, e, y, 3)
    b, cov, phi, _ = oc.glm_poisson(yv, X)
    m = sm.GLM(yv, X, family=sm.families.Poisson()).fit(scale="X2")
    assert phi > 1 and math.isclose(phi, m.scale, rel_tol=1e-8)
    assert np.allclose(b, m.params, atol=1e-8)
    assert np.allclose(np.sqrt(np.diag(cov)), m.bse, rtol=1e-6)


def teste_sem_exposicao_devolve_none():
    d = pd.date_range("2020-01-01", "2020-12-31")
    assert oc.defasagem(d, np.zeros(len(d)), np.ones(len(d))) is None


def teste_observado_esperado():
    d = pd.date_range("2020-01-01", "2020-01-31")
    y = np.full(len(d), 2.0)
    y[10:15] = 5
    t = serie([30.0] * 10 + [36.0] * 5 + [30.0] * 16)
    ep = oc.episodios(t, REF)
    oe = oc.observado_esperado(d, y, ep, janela=2)
    assert oe.iloc[0]["observado"] == 5 * 5 + 2 * 2 and oe.iloc[0]["esperado"] == 7 * 2.0


def teste_bloco_do_painel_com_dados_inventados():
    with tempfile.TemporaryDirectory() as tmp:
        raiz = cs.montar_raiz(RAIZ, os.path.join(tmp, "r"))
        saida = os.path.join(tmp, "d.json")
        for k in (1, 2):
            subprocess.run([sys.executable, os.path.join(RAIZ, "painel", "gerar_dados_html.py"), "--raiz", raiz,
                            "--saida", saida if k == 1 else saida + "2", "--exportacoes", os.path.join(tmp, f"e{k}")],
                           check=True, capture_output=True)
        with open(saida, "rb") as f1, open(saida + "2", "rb") as f2:
            assert f1.read() == f2.read(), "geração não determinística"
        with open(saida, encoding="utf-8") as f:
            c = json.load(f)["calor"]
    assert c["disponivel"] and len(c["tmax"]) == 4018 and len(c["fonte"]) == 4018
    assert c["dias_por_fonte"] == {"preenchida": 2, "principal": 4013, "sem_dado": 3}
    ondas = [e for e in c["episodios"] if e["dias"] >= 5]
    assert len(ondas) == len(cs.ONDAS) and all("oe" in e for e in ondas)
    assert sum(v["vermelho"] for v in c["por_ano"].values()) == len(cs.ONDAS)
    for ex in ("onda", "dia_quente"):
        for g in ("resp", "cardio", "cardiorresp"):
            m = c["modelos"][ex][g]
            assert len(m["lags"]) == 8 and m["acumulado"]["inf"] < m["acumulado"]["rr"] < m["acumulado"]["sup"]


def teste_json_publicado_coerente_com_dados_clima():
    with open(os.path.join(RAIZ, "docs", "dados.json"), encoding="utf-8") as f:
        c = json.load(f)["calor"]
    tem = os.path.exists(os.path.join(RAIZ, "dados", "clima", "temperatura_diaria.csv"))
    assert c["disponivel"] is tem
    if tem:
        assert len(c["tmax"]) == 4018


def teste_comparacao_entre_estacoes():
    t = cs.temperatura()["tmax"]
    rng = np.random.default_rng(2)
    df = pd.DataFrame({"A741": t, "A705": (t + rng.normal(0, 0.5, len(t)) + 0.5).round(1)})
    df.loc["2020-05-25":"2022-04-26", "A741"] = np.nan
    df.index.name = "data"
    with tempfile.TemporaryDirectory() as tmp:
        ent, sai = os.path.join(tmp, "e.csv"), os.path.join(tmp, "c.md")
        df.to_csv(ent)
        subprocess.run([sys.executable, os.path.join(RAIZ, "validacao", "comparar_estacoes.py"),
                        "--entrada", ent, "--saida", sai], check=True, capture_output=True)
        with open(sai, encoding="utf-8") as f:
            txt = f.read()
    assert "| A741 + A705 na falha |" in txt and "01/10/2020 (8 d)" in txt
    linha_a741 = [l for l in txt.splitlines() if l.startswith("- **A741:**")][0]
    assert "2020" not in linha_a741
