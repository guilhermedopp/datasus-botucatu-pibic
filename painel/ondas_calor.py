"""Ondas de calor pelo critério do INMET e relação exploratória com as internações.

Critério (INMET, citado em IEA/USP, Ondas de calor e soluções baseadas na natureza):
um dia é "quente" quando a temperatura máxima diária supera em pelo menos 5 °C a temperatura
máxima média do mês (média das máximas diárias daquele mês). Onda de calor = pelo menos 5 dias
quentes seguidos. Os alertas do INMET vão por duração: 2 a 3 dias (amarelo), 3 a 5 (laranja),
mais de 5 (vermelho). As faixas se sobrepõem no texto; aqui cada limite vai para a classe mais
grave, o que deixa as três classes sem sobreposição e coerente com "pelo menos cinco dias":
    amarelo = 2 dias · laranja = 3–4 dias · vermelho (onda de calor) = 5 dias ou mais
Um dia sem temperatura interrompe a sequência (não dá para afirmar que foi quente).

Referência da máxima média mensal (12 valores, um por mês do ano):
  "normal":  Normal Climatológica 1991–2020 do INMET da estação, se o arquivo
             dados/clima/normal_tmax.csv existir (colunas mes, tmax_media);
  "periodo": média das máximas diárias da própria estação em 2015–2025 (padrão sem a normal).

Relação com as internações (exploratória, sem inferência causal):
  regressão de Poisson com sobredispersão (quasi-Poisson) da contagem diária, com defasagens de
  0 a 7 dias da exposição, estratos de ano e mês (controlam sazonalidade e tendência) e dia da
  semana. RR por defasagem e RR acumulado 0–7 (soma dos coeficientes). Implementação própria
  em numpy (IRLS), conferida contra o statsmodels em validacao/.
"""
import math

import numpy as np
import pandas as pd

LIMIAR_C = 5.0
DEFASAGEM_MAX = 7
NIVEIS = [("amarelo", 2, 2), ("laranja", 3, 4), ("vermelho", 5, None)]
DIAS_ONDA = 5
SEMANA = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]


def carregar_temperatura(caminho):
    d = pd.read_csv(caminho, parse_dates=["data"], index_col="data")
    return d


def referencia_mensal(tmax, normal=None, anos=(2015, 2025)):
    """12 valores (jan..dez). Com `normal` (Series indexada por mês 1..12) usa a normal."""
    if normal is not None:
        ref = pd.Series(normal, dtype=float).reindex(range(1, 13))
        if ref.isna().any():
            raise ValueError("A normal precisa ter os 12 meses.")
        return ref, "normal"
    t = tmax.loc[f"{anos[0]}-01-01":f"{anos[1]}-12-31"].dropna()
    return t.groupby(t.index.month).mean().reindex(range(1, 13)), "periodo"


def nivel(dias):
    for nome, lo, hi in NIVEIS:
        if dias >= lo and (hi is None or dias <= hi):
            return nome
    return None


def dias_quentes(tmax, ref, limiar=LIMIAR_C):
    """Série booleana (NaN onde não há temperatura): tmax >= ref do mês + limiar."""
    lim = pd.Series(tmax.index.month, index=tmax.index).map(ref) + limiar
    q = (tmax >= lim - 1e-9).astype(float)
    q[tmax.isna()] = np.nan
    return q, tmax - (lim - limiar)


def episodios(tmax, ref, limiar=LIMIAR_C, min_dias=2):
    """Sequências de dias quentes com pelo menos `min_dias` dias. Dia sem dado interrompe."""
    q, excesso = dias_quentes(tmax, ref, limiar)
    linhas, ini = [], None
    idx = list(q.index)
    for k, dia in enumerate(idx + [None]):
        quente = dia is not None and q[dia] == 1
        seguido = dia is not None and ini is not None and (dia - idx[k - 1]).days == 1
        if quente and (ini is None or not seguido):
            if ini is not None:
                linhas.append((ini, idx[k - 1]))
            ini = dia
        elif not quente and ini is not None:
            linhas.append((ini, idx[k - 1]))
            ini = None
    out = []
    for a, b in linhas:
        n = (b - a).days + 1
        if n < min_dias:
            continue
        t = tmax.loc[a:b]
        e = excesso.loc[a:b]
        out.append({"inicio": a, "fim": b, "dias": n, "tmax_max": float(t.max()),
                    "tmax_media": float(t.mean()), "excesso_max": float(e.max()),
                    "excesso_medio": float(e.mean()), "nivel": nivel(n)})
    return pd.DataFrame(out, columns=["inicio", "fim", "dias", "tmax_max", "tmax_media",
                                      "excesso_max", "excesso_medio", "nivel"])


def marcar(datas, ep, min_dias=DIAS_ONDA):
    """1 nos dias dentro de episódios com pelo menos `min_dias` dias."""
    m = pd.Series(0.0, index=datas)
    for _, e in ep[ep["dias"] >= min_dias].iterrows():
        m.loc[e["inicio"]:e["fim"]] = 1.0
    return m


# ── Regressão de Poisson com sobredispersão ─────────────────────────────────────
def glm_poisson(y, X, iter_max=100, tol=1e-10):
    """IRLS com ligação log. Devolve beta, covariância quasi-Poisson, dispersão e mu."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    mu = np.full_like(y, y.mean() if y.mean() > 0 else 1.0) + 0.1
    eta = np.log(mu)
    beta = np.zeros(X.shape[1])
    for _ in range(iter_max):
        z = eta + (y - mu) / mu
        w = mu
        XtW = X.T * w
        novo = np.linalg.solve(XtW @ X, XtW @ z)
        eta = X @ novo
        eta = np.clip(eta, -30, 30)
        mu = np.exp(eta)
        if np.max(np.abs(novo - beta)) < tol:
            beta = novo
            break
        beta = novo
    n, p = X.shape
    phi = float(np.sum((y - mu) ** 2 / mu) / (n - p))
    cov = np.linalg.inv((X.T * mu) @ X)
    return beta, cov * max(phi, 1.0), phi, mu


def _p_normal(z):
    return math.erfc(abs(z) / math.sqrt(2))


def matriz_defasagem(datas, exposicao, y, defasagem_max=DEFASAGEM_MAX):
    """Monta y, X (defasagens + dia da semana + estratos ano-mês) e os nomes das colunas."""
    e = pd.Series(exposicao, index=datas, dtype=float)
    lags = pd.DataFrame({f"lag{k}": e.shift(k) for k in range(defasagem_max + 1)})
    base = pd.DataFrame({"y": pd.Series(y, index=datas, dtype=float)}).join(lags)
    base = base.dropna()
    estrato = base.index.strftime("%Y-%m")
    tot = base["y"].groupby(estrato).transform("sum")
    base = base[tot.values > 0]
    estrato = base.index.strftime("%Y-%m")
    dow = pd.get_dummies(base.index.dayofweek, prefix="dow", drop_first=True, dtype=float)
    est = pd.get_dummies(estrato, prefix="m", dtype=float)
    X = np.column_stack([base[[f"lag{k}" for k in range(defasagem_max + 1)]].values, dow.values, est.values])
    nomes = [f"lag{k}" for k in range(defasagem_max + 1)] + list(dow.columns) + list(est.columns)
    return base["y"].values, X, nomes, base.index


def defasagem(datas, exposicao, y, defasagem_max=DEFASAGEM_MAX):
    """RR por defasagem 0..L, RR acumulado e informação de quantos dias e eventos entram."""
    yv, X, nomes, usados = matriz_defasagem(datas, exposicao, y, defasagem_max)
    k = defasagem_max + 1
    expostos = X[:, :k].sum(axis=0)
    if X[:, 0].sum() == 0:
        return None
    beta, cov, phi, _ = glm_poisson(yv, X)
    z95 = 1.959963984540054
    lags = []
    for j in range(k):
        b, se = beta[j], math.sqrt(cov[j, j])
        lags.append({"lag": j, "rr": math.exp(b), "inf": math.exp(b - z95 * se),
                     "sup": math.exp(b + z95 * se), "p": _p_normal(b / se), "dias_expostos": int(expostos[j])})
    s = beta[:k].sum()
    se_s = math.sqrt(cov[:k, :k].sum())
    return {"lags": lags,
            "acumulado": {"rr": math.exp(s), "inf": math.exp(s - z95 * se_s), "sup": math.exp(s + z95 * se_s),
                          "p": _p_normal(s / se_s)},
            "dispersao": phi, "dias_no_modelo": int(len(yv)), "media_diaria": float(yv.mean())}


def observado_esperado(datas, y, ep, janela=DEFASAGEM_MAX, min_dias=DIAS_ONDA):
    """Para cada onda: internações do início ao fim + `janela` dias, contra o esperado pela
    média diária dos dias não expostos do mesmo ano e mês (mesmo dia da semana não é exigido).
    Dias expostos = dentro de qualquer onda ou até `janela` dias depois dela."""
    y = pd.Series(y, index=datas, dtype=float)
    ondas = ep[ep["dias"] >= min_dias]
    exposto = pd.Series(False, index=datas)
    for _, e in ondas.iterrows():
        exposto.loc[e["inicio"]:e["fim"] + pd.Timedelta(days=janela)] = True
    mes = y.index.strftime("%Y-%m")
    media_nao = y[~exposto.values].groupby(mes[~exposto.values]).mean()
    out = []
    for _, e in ondas.iterrows():
        dias = y.loc[e["inicio"]:e["fim"] + pd.Timedelta(days=janela)]
        if dias.empty:
            continue
        esp = pd.Series(dias.index.strftime("%Y-%m"), index=dias.index).map(media_nao)
        out.append({"inicio": e["inicio"], "observado": int(dias.sum()),
                    "esperado": float(esp.sum()) if esp.notna().all() else float("nan"),
                    "dias": int(len(dias))})
    return pd.DataFrame(out, columns=["inicio", "observado", "esperado", "dias"])


def resumo_por_ano(ep, anos):
    out = {}
    for a in anos:
        e = ep[pd.to_datetime(ep["inicio"]).dt.year == a]
        out[a] = {n: int((e["nivel"] == n).sum()) for n, _, _ in NIVEIS}
        out[a]["dias_em_onda"] = int(e.loc[e["dias"] >= DIAS_ONDA, "dias"].sum())
    return out


# ── Bloco do painel (dados.json) ────────────────────────────────────────────────
DESFECHOS = {"resp": "Respiratórias", "cardio": "Cardiovasculares", "cardiorresp": "Respiratórias + cardiovasculares"}
EXPOSICOES = {"onda": "dia dentro de onda de calor (5 dias ou mais)",
              "dia_quente": "dia quente (máxima ≥ média do mês + 5 °C), em qualquer sequência"}
FONTE_COD = {"principal": 0, "preenchida": 1, "sem_dado": 2}


def _r(x, n=3):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return round(float(x), n)


def _p(p):
    return None if p is None or math.isnan(p) else float(f"{p:.4g}")


def ler_entradas(raiz):
    """(temperatura, normal ou None, versão) de dados/clima/, ou None se não houver dados."""
    import json
    import os
    pasta = os.path.join(raiz, "dados", "clima")
    arq = os.path.join(pasta, "temperatura_diaria.csv")
    if not os.path.exists(arq):
        return None
    t = carregar_temperatura(arq)
    normal = None
    an = os.path.join(pasta, "normal_tmax.csv")
    if os.path.exists(an):
        n = pd.read_csv(an)
        normal = pd.Series(n["tmax_media"].values, index=n["mes"].astype(int).values)
    versao = {}
    av = os.path.join(pasta, "clima_versao.json")
    if os.path.exists(av):
        with open(av, encoding="utf-8") as f:
            versao = json.load(f)
    return t, normal, versao


def analisar(t, normal, internacoes):
    """Tudo o que o painel e as exportações usam. `internacoes`: DataFrame diário 2015–2025."""
    datas = internacoes.index
    tmax = t["tmax"].reindex(pd.date_range(min(t.index.min(), datas[0] - pd.Timedelta(days=DEFASAGEM_MAX)),
                                           datas[-1], freq="D"))
    ref, modo = referencia_mensal(tmax, normal)
    ep = episodios(tmax, ref)
    ep = ep[ep["fim"] >= datas[0]].reset_index(drop=True)
    quente, excesso = dias_quentes(tmax, ref)
    onda = marcar(tmax.index, ep)
    onda[tmax.isna()] = np.where(onda[tmax.isna()] == 1, 1, np.nan)
    y = {"resp": internacoes["resp"], "cardio": internacoes["cardio"],
         "cardiorresp": internacoes["resp"] + internacoes["cardio"]}
    expos = {"onda": onda, "dia_quente": quente}
    mod = {}
    for ne, e in expos.items():
        mod[ne] = {}
        for g, yy in y.items():
            # a exposição começa 7 dias antes para as defasagens dos primeiros dias
            ee = e.reindex(pd.date_range(datas[0] - pd.Timedelta(days=DEFASAGEM_MAX), datas[-1]))
            yy2 = yy.reindex(ee.index)
            r = defasagem(ee.index, ee.values, yy2.values)
            mod[ne][g] = r
    oe = {g: observado_esperado(datas, y[g].values, ep) for g in y}
    alternativa = None
    if normal is not None:
        ref2, _ = referencia_mensal(tmax, None)
        ep2 = episodios(tmax, ref2)
        ep2 = ep2[ep2["fim"] >= datas[0]]
        alternativa = {"modo": "periodo", "valores": ref2, "episodios": ep2}
    return {"tmax": tmax, "ref": ref, "modo": modo, "episodios": ep, "quente": quente,
            "excesso": excesso, "onda": onda, "modelos": mod, "oe": oe, "alternativa": alternativa}


def bloco_json(raiz, internacoes):
    ent = ler_entradas(raiz)
    if ent is None:
        return {"disponivel": False,
                "como_gerar": "python clima/baixar_inmet.py; depois python painel/gerar_dados_html.py"}, None
    t, normal, versao = ent
    a = analisar(t, normal, internacoes)
    datas = internacoes.index
    tm = a["tmax"].reindex(datas)
    fonte = t["fonte_tmax"].reindex(datas).fillna("sem_dado") if "fonte_tmax" in t else \
        pd.Series(np.where(tm.notna(), "principal", "sem_dado"), index=datas)
    ep = a["episodios"]
    eps = []
    for k, e in ep.iterrows():
        item = {"inicio": e["inicio"].strftime("%Y-%m-%d"), "fim": e["fim"].strftime("%Y-%m-%d"),
                "dias": int(e["dias"]), "nivel": e["nivel"], "tmax_max": _r(e["tmax_max"], 1),
                "excesso_max": _r(e["excesso_max"], 1), "excesso_medio": _r(e["excesso_medio"], 1)}
        if e["dias"] >= DIAS_ONDA:
            item["oe"] = {}
            for g, df in a["oe"].items():
                linha = df[df["inicio"] == e["inicio"]]
                if len(linha):
                    item["oe"][g] = [int(linha["observado"].iloc[0]), _r(linha["esperado"].iloc[0], 1)]
        eps.append(item)
    modelos = {}
    for ne, por_g in a["modelos"].items():
        modelos[ne] = {}
        for g, r in por_g.items():
            if r is None:
                modelos[ne][g] = None
                continue
            modelos[ne][g] = {
                "lags": [[l["lag"], _r(l["rr"]), _r(l["inf"]), _r(l["sup"]), _p(l["p"]), l["dias_expostos"]]
                         for l in r["lags"]],
                "acumulado": {"rr": _r(r["acumulado"]["rr"]), "inf": _r(r["acumulado"]["inf"]),
                              "sup": _r(r["acumulado"]["sup"]), "p": _p(r["acumulado"]["p"])},
                "dispersao": _r(r["dispersao"]), "dias_no_modelo": r["dias_no_modelo"]}
    anos = sorted(set(datas.year))
    oe_total = {}
    for g, df in a["oe"].items():
        oe_total[g] = [int(df["observado"].sum()), _r(df["esperado"].sum(), 1)] if len(df) else None
    bloco = {
        "disponivel": True,
        "origem": versao.get("origem", ""),
        "estacao": versao.get("estacao", {}),
        "preenchimento": versao.get("preenchimento"),
        "dias_por_fonte": {k: int(v) for k, v in fonte.value_counts().sort_index().items()},
        "referencia": {"modo": a["modo"], "valores": [_r(v, 2) for v in a["ref"].values]},
        "limiar_c": LIMIAR_C, "dias_onda": DIAS_ONDA, "defasagem_max": DEFASAGEM_MAX,
        "niveis": [[n, lo, hi] for n, lo, hi in NIVEIS],
        "tmax": [_r(v, 1) for v in tm.values],
        "fonte": [FONTE_COD.get(f, 2) for f in fonte.values],
        "episodios": eps,
        "por_ano": {str(k): v for k, v in resumo_por_ano(ep, anos).items()},
        "modelos": modelos,
        "observado_esperado_total": oe_total,
    }
    if a["alternativa"] is not None:
        e2 = a["alternativa"]["episodios"]
        bloco["sensibilidade_referencia"] = {
            "modo": "periodo", "valores": [_r(v, 2) for v in a["alternativa"]["valores"].values],
            "ondas": int((e2["dias"] >= DIAS_ONDA).sum()), "episodios": int(len(e2))}
    return bloco, a


def linhas_exportacao(bloco, a, datas):
    """(diaria, episodios, defasagem) para os CSVs."""
    ref = a["ref"]
    diaria = []
    for i, d in enumerate(datas):
        tm = bloco["tmax"][i]
        r = float(ref[d.month])
        q = a["quente"].get(d, np.nan)
        diaria.append([d.strftime("%Y-%m-%d"), tm, round(r, 2), round(r + LIMIAR_C, 2),
                       None if tm is None else round(tm - r, 1),
                       None if q != q else int(q), int(a["onda"].get(d, 0) == 1),
                       ["principal", "preenchida", "sem_dado"][bloco["fonte"][i]]])
    eps = []
    for e in bloco["episodios"]:
        oe = e.get("oe", {})
        eps.append([e["inicio"], e["fim"], e["dias"], e["nivel"], e["tmax_max"], e["excesso_max"],
                    e["excesso_medio"]] + sum(([*(oe.get(g) or [None, None])] for g in DESFECHOS), []))
    lags = []
    for ne, por_g in bloco["modelos"].items():
        for g, r in por_g.items():
            if r is None:
                continue
            for l in r["lags"]:
                lags.append([ne, g, l[0], l[1], l[2], l[3], l[4], l[5]])
            ac = r["acumulado"]
            lags.append([ne, g, "0-7", ac["rr"], ac["inf"], ac["sup"], ac["p"], None])
    return diaria, eps, lags
