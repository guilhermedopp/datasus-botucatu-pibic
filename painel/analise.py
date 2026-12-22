"""Funções de análise do painel (sem Streamlit, para poder testar à parte).

- Leitura dos CSVs anuais (DATA_EXATA;GRUPO_DOENCA;Total_Internacoes_Dia) em uma tabela
  diária única, com os dias sem internação preenchidos com zero.
- Limiar de dia atípico pela distribuição de Poisson, usando a média diária do mês.
- Perfil sazonal (média diária por mês, contando os zeros).
- Mann-Kendall (com correção de empates) e inclinação de Theil-Sen, anual e sazonal.
- Taxas por 100 mil habitantes por faixa etária (quando houver idade e população).
"""
from __future__ import annotations

import glob
import math
import os

import numpy as np
import pandas as pd

GRUPOS = {
    "diarreicas": "Diarreicas e Infecciosas Intestinais (A00-A09)",
    "cardio": "Cardiovasculares (I00-I99)",
    "resp": "Respiratórias (J00-J99)",
}
NOME_PARA_GRUPO = {v: k for k, v in GRUPOS.items()}
FAIXAS = {"menor5": "0 a 4 anos", "5a64": "5 a 64 anos", "65mais": "65 anos ou mais"}
ANOS_COVID = (2020, 2021)


# ── Leitura ────────────────────────────────────────────────────────────────────
def pasta_original(base: str) -> str:
    """Pasta da série original: <base>/dados/original/ se tiver CSVs; senão a própria <base>."""
    for p in (os.path.join(base, "dados", "original"), base):
        if glob.glob(os.path.join(p, "botucatu_*.csv")):
            return p
    return os.path.join(base, "dados", "original")


def carregar_serie(pasta: str) -> pd.DataFrame:
    """Lê botucatu_*.csv de `pasta` e devolve uma tabela diária (índice = data,
    colunas = diarreicas, cardio, resp) com zero nos dias sem internação, do 1º de
    janeiro do primeiro ano ao 31 de dezembro do último. Vazia se não houver CSV."""
    arquivos = sorted(glob.glob(os.path.join(pasta, "botucatu_*.csv")))
    if not arquivos:
        return pd.DataFrame(columns=list(GRUPOS))
    df = pd.concat([pd.read_csv(a, sep=";", encoding="utf-8-sig") for a in arquivos],
                   ignore_index=True)
    df["DATA_EXATA"] = pd.to_datetime(df["DATA_EXATA"])
    df["grupo"] = df["GRUPO_DOENCA"].map(NOME_PARA_GRUPO)
    desconhecidos = df.loc[df["grupo"].isna(), "GRUPO_DOENCA"].unique()
    if len(desconhecidos):
        raise ValueError(f"Grupo de doença desconhecido nos CSVs: {list(desconhecidos)}")
    largo = df.pivot_table(index="DATA_EXATA", columns="grupo",
                           values="Total_Internacoes_Dia", aggfunc="sum")
    anos = df["DATA_EXATA"].dt.year
    datas = pd.date_range(f"{anos.min()}-01-01", f"{anos.max()}-12-31", freq="D")
    largo = largo.reindex(index=datas, columns=list(GRUPOS)).fillna(0).astype(int)
    largo.index.name = "data"
    return largo


def carregar_faixas(caminho: str) -> pd.DataFrame | None:
    """Lê as contagens por faixa etária (colunas resp_menor5, cardio_65mais...).

    Aceita internacoes_mensal_detalhado.csv (coluna `mes`, AAAA-MM; o arquivo público) ou a
    versão diária completa que o extrator deixa em dados_brutos/ (coluna `data`). O índice é
    uma data; as taxas somam por ano, então as duas servem."""
    if not os.path.exists(caminho):
        return None
    t = pd.read_csv(caminho)
    if "mes" in t.columns:
        t["data"] = pd.to_datetime(t.pop("mes") + "-01")
    else:
        t["data"] = pd.to_datetime(t["data"])
    return t.set_index("data")


def carregar_populacao(caminho: str) -> pd.DataFrame | None:
    """Lê a população por ano e faixa: colunas ano;faixa;populacao
    (faixa = menor5, 5a64, 65mais ou total)."""
    if not os.path.exists(caminho):
        return None
    pop = pd.read_csv(caminho, sep=";", encoding="utf-8-sig")
    faltando = {"ano", "faixa", "populacao"} - set(pop.columns)
    if faltando:
        raise ValueError(f"populacao_botucatu.csv sem as colunas {sorted(faltando)}")
    return pop


# ── Dias atípicos (Poisson) ────────────────────────────────────────────────────
def limiar_poisson(lam: float, alfa: float = 0.01) -> int:
    """Menor k tal que P(X >= k) <= alfa, com X ~ Poisson(lam)."""
    if lam <= 0:
        return 1
    k, p, acumulada = 0, math.exp(-lam), 0.0
    while True:
        acumulada += p              # P(X <= k)
        if 1.0 - acumulada <= alfa:  # P(X >= k+1)
            return k + 1
        k += 1
        p *= lam / k


def dias_atipicos(serie: pd.Series, alfa: float = 0.01) -> pd.DataFrame:
    """Para cada dia: média diária do mesmo mês e ano (lam), limiar de Poisson e se o dia
    passou do limiar. Usa a média do próprio mês para que tendência e estação não gerem
    alarmes; um surto que dure o mês inteiro sobe a própria média e aparece na aba de
    sazonalidade, não aqui."""
    lam = serie.groupby([serie.index.year, serie.index.month]).transform("mean")
    limiar = lam.map(lambda l: limiar_poisson(l, alfa))
    return pd.DataFrame({"valor": serie, "lam": lam, "limiar": limiar,
                         "atipico": (serie >= limiar) & (serie > 0)})


# ── Sazonalidade ───────────────────────────────────────────────────────────────
def perfil_sazonal(diario: pd.DataFrame, anos: list[int] | None = None) -> pd.DataFrame:
    """Média diária por mês do ano (com zeros), por grupo; também mínimo e máximo entre
    os anos (média de cada mês em cada ano)."""
    d = diario if anos is None else diario[diario.index.year.isin(anos)]
    mensal = d.groupby([d.index.year, d.index.month]).mean()
    mensal.index.names = ["ano", "mes"]
    saida = {}
    for g in d.columns:
        m = mensal[g].unstack("ano")
        saida[(g, "media")] = d[g].groupby(d.index.month).mean()
        saida[(g, "min_anos")] = m.min(axis=1)
        saida[(g, "max_anos")] = m.max(axis=1)
    out = pd.DataFrame(saida)
    out.index.name = "mes"
    return out


# Estações do hemisfério Sul com as datas aproximadas usadas no painel do relatório final
# (verão de 21/12 a 19/03, outono de 20/03 a 20/06, inverno de 21/06 a 21/09, primavera de
# 22/09 a 20/12). Cada ano civil reúne as duas partes do seu verão: 01/01–19/03 e 21/12–31/12.
ESTACOES = ["Verão", "Outono", "Inverno", "Primavera"]


def estacao(indice: pd.DatetimeIndex) -> np.ndarray:
    """Índice da estação (0 verão, 1 outono, 2 inverno, 3 primavera) de cada data."""
    md = indice.month * 100 + indice.day
    return np.select([(md < 320) | (md >= 1221), md < 621, md < 922], [0, 1, 2], default=3)


def perfil_estacoes(diario: pd.DataFrame) -> dict:
    """Por grupo e estação: média de internações por dia (com zeros), média só dos dias com
    internação, e a menor e a maior média anual da estação com seus anos (ano civil)."""
    est = estacao(diario.index)
    anos = diario.index.year
    out = {}
    for g in diario.columns:
        v = diario[g]
        por_ano = v.groupby([anos, est]).mean().unstack()
        out[g] = {
            "media": [float(v[est == k].mean()) for k in range(4)],
            "sem_zeros": [float(v[(est == k) & (v > 0)].mean()) if ((est == k) & (v > 0)).any()
                          else float("nan") for k in range(4)],
            "min": [float(por_ano[k].min()) for k in range(4)],
            "max": [float(por_ano[k].max()) for k in range(4)],
            "ano_min": [int(por_ano[k].idxmin()) for k in range(4)],
            "ano_max": [int(por_ano[k].idxmax()) for k in range(4)],
            "por_ano": {int(a): [float(x) for x in linha] for a, linha in por_ano.iterrows()},
        }
    return out


def perfil_sem_zeros(diario: pd.DataFrame) -> pd.DataFrame:
    """Média por mês só dos dias com internação, como no relatório final (só para comparar)."""
    return diario.where(diario > 0).groupby(diario.index.month).mean()


# ── Tendência ──────────────────────────────────────────────────────────────────
def _s_e_var(x) -> tuple[float, float]:
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    s = 0.0
    for i in range(n - 1):
        s += np.sign(x[i + 1:] - x[i]).sum()
    _, t = np.unique(x, return_counts=True)
    var = (n * (n - 1) * (2 * n + 5) - (t * (t - 1) * (2 * t + 5)).sum()) / 18.0
    return s, var


def _z_p(s: float, var: float) -> tuple[float, float]:
    if var <= 0:
        return 0.0, 1.0
    if s > 0:
        z = (s - 1) / math.sqrt(var)
    elif s < 0:
        z = (s + 1) / math.sqrt(var)
    else:
        z = 0.0
    return z, math.erfc(abs(z) / math.sqrt(2))  # bicaudal


def theil_sen(x, t=None) -> tuple[float, float]:
    """Inclinação (mediana das inclinações entre pares) e intercepto (Conover)."""
    x = np.asarray(x, dtype=float)
    t = np.arange(len(x), dtype=float) if t is None else np.asarray(t, dtype=float)
    ok = ~np.isnan(x)
    x, t = x[ok], t[ok]
    inc = [(x[j] - x[i]) / (t[j] - t[i])
           for i in range(len(x)) for j in range(i + 1, len(x)) if t[j] != t[i]]
    if not inc:
        return float("nan"), float("nan")
    b = float(np.median(inc))
    return b, float(np.median(x) - b * np.median(t))


def mann_kendall(x, t=None) -> dict:
    """Mann-Kendall com correção de empates; tau = S / (n(n-1)/2)."""
    x = np.asarray(x, dtype=float)
    n = int((~np.isnan(x)).sum())
    s, var = _s_e_var(x)
    z, p = _z_p(s, var)
    b, a = theil_sen(x, t)
    return {"n": n, "S": s, "tau": s / (n * (n - 1) / 2) if n > 1 else float("nan"),
            "Z": z, "p": p, "theil_sen": b, "intercepto": a}


def mann_kendall_sazonal(mensal: pd.Series) -> dict:
    """Mann-Kendall sazonal (Hirsch et al., 1982) em totais mensais: compara cada mês só
    com o mesmo mês dos outros anos. `mensal` tem índice (ano, mes).
    Inclinação de Theil-Sen sazonal em internações/mês por ano."""
    s_tot, var_tot, inclinacoes = 0.0, 0.0, []
    for _, serie in mensal.groupby(level="mes"):
        anos = serie.index.get_level_values("ano").to_numpy(dtype=float)
        v = serie.to_numpy(dtype=float)
        s, var = _s_e_var(v)
        s_tot += s
        var_tot += var
        inclinacoes += [(v[j] - v[i]) / (anos[j] - anos[i])
                        for i in range(len(v)) for j in range(i + 1, len(v))]
    z, p = _z_p(s_tot, var_tot)
    return {"S": s_tot, "Z": z, "p": p,
            "theil_sen": float(np.median(inclinacoes)) if inclinacoes else float("nan")}


def totais_anuais(diario: pd.DataFrame) -> pd.DataFrame:
    t = diario.groupby(diario.index.year).sum()
    t.index.name = "ano"
    return t


def totais_mensais(diario: pd.DataFrame) -> pd.DataFrame:
    m = diario.groupby([diario.index.year, diario.index.month]).sum()
    m.index.names = ["ano", "mes"]
    return m


# ── Taxas ──────────────────────────────────────────────────────────────────────
def taxas_por_faixa(faixas_diario: pd.DataFrame, pop: pd.DataFrame, grupo: str) -> pd.DataFrame:
    """Internações por 100 mil habitantes por ano e faixa etária para um grupo.
    Só calcula onde há população informada; o resto sai vazio."""
    linhas = []
    anos = faixas_diario.index.year
    for faixa in list(FAIXAS) + ["total"]:
        col = f"{grupo}_{faixa}"
        if col not in faixas_diario:
            continue
        casos = faixas_diario[col].groupby(anos).sum()
        p = pop[pop["faixa"] == faixa].set_index("ano")["populacao"]
        for ano, c in casos.items():
            habitantes = p.get(ano, np.nan)
            linhas.append({"ano": ano, "faixa": faixa, "internacoes": int(c),
                           "populacao": habitantes,
                           "taxa_100mil": c / habitantes * 1e5 if habitantes and habitantes > 0 else np.nan})
    return pd.DataFrame(linhas)


# ══════════════════════════════════════════════════════════════════════════════
# Análises complementares (22/12/2026). Não substituem as análises acima, que são as do
# relatório final e do painel até o commit 898008d; ficam separadas e identificadas como
# complementares até a orientação decidir se alguma vira análise principal.
# Conferidas contra scipy.stats.theilslopes e pymannkendall (validacao/conferencia_independente.py).
# ══════════════════════════════════════════════════════════════════════════════
Z_975 = 1.959963984540054  # quantil 97,5% da normal padrão


def autocorrelacao(x, lags=(1,)) -> dict:
    """Autocorrelação amostral (estimador usual: covariância defasada sobre a variância total,
    ambas em torno da média). Também devolve o limite aproximado ±1,96/√n, abaixo do qual a
    autocorrelação não se distingue de zero. Com poucos pontos (11 anos) o estimador é instável."""
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    xm = x - x.mean()
    den = float((xm ** 2).sum())
    out = {"n": n, "limite_95": Z_975 / math.sqrt(n) if n else float("nan")}
    for k in lags:
        out[k] = float((xm[:-k] * xm[k:]).sum() / den) if den > 0 and n > k else float("nan")
    return out


def correlacao_anos_seguidos(x) -> float:
    """Correlação de Pearson entre cada ano e o seguinte (pares x[t], x[t+1])."""
    x = np.asarray(x, dtype=float)
    return float(np.corrcoef(x[:-1], x[1:])[0, 1])


def residuos_sazonais(mensal: pd.Series) -> pd.Series:
    """Totais mensais menos a média do mesmo mês do ano (tira o ciclo sazonal médio),
    na ordem do tempo. Usado só para medir a autocorrelação entre meses seguidos."""
    m = mensal.sort_index()
    return m - m.groupby(level="mes").transform("mean")


def theil_sen_ic(x, t=None, nivel: float = 0.95) -> dict:
    """Inclinação de Theil-Sen com intervalo de confiança pelo método de Sen (1968), o mesmo de
    scipy.stats.theilslopes: usa a variância de S do Mann-Kendall (com empates) para escolher as
    posições na lista ordenada de inclinações. Supõe observações independentes; com
    autocorrelação positiva o intervalo tende a ficar estreito demais."""
    x = np.asarray(x, dtype=float)
    t = np.arange(len(x), dtype=float) if t is None else np.asarray(t, dtype=float)
    ok = ~np.isnan(x)
    x, t = x[ok], t[ok]
    inc = np.sort([(x[j] - x[i]) / (t[j] - t[i])
                   for i in range(len(x)) for j in range(i + 1, len(x)) if t[j] != t[i]])
    b = float(np.median(inc))
    _, var = _s_e_var(x)
    z = _z_bicaudal(nivel)
    nt = len(inc)
    ru = int(np.round((nt + z * math.sqrt(var)) / 2.0)) + 1
    rl = int(np.round((nt - z * math.sqrt(var)) / 2.0))
    ru = min(ru, nt) - 1
    rl = max(rl, 1) - 1
    return {"inclinacao": b, "ic_inf": float(inc[rl]), "ic_sup": float(inc[ru]), "nivel": nivel,
            "pares": nt}


def _z_bicaudal(nivel: float) -> float:
    """Quantil da normal padrão para um intervalo bicaudal (inversa por bissecção com erfc,
    para não depender do scipy)."""
    alvo = 1 - nivel  # P(|Z| > z)
    lo, hi = 0.0, 10.0
    for _ in range(200):
        meio = (lo + hi) / 2
        if math.erfc(meio / math.sqrt(2)) > alvo:
            lo = meio
        else:
            hi = meio
    return (lo + hi) / 2


def _postos(x):
    """Posto de cada valor (empates recebem o posto médio), como em Hirsch e Slack (1984)."""
    x = np.asarray(x, dtype=float)
    return np.array([(len(x) + 1 + np.sign(x[j] - x).sum()) / 2 for j in range(len(x))])


def _k_concordancia(x, z):
    k = 0.0
    for i in range(len(x) - 1):
        k += np.sign((x[i + 1:] - x[i]) * (z[i + 1:] - z[i])).sum()
    return k


def mann_kendall_sazonal_dependencia(mensal: pd.Series) -> dict:
    """Mann-Kendall sazonal com correção para dependência entre os meses (Hirsch e Slack, 1984).
    S é o mesmo do teste sazonal de Hirsch et al. (1982); a variância passa a incluir as
    covariâncias entre os S de meses diferentes, estimadas pelos postos dentro de cada mês.
    Exige a mesma quantidade de anos em todos os meses (sem falhas)."""
    tabela = mensal.unstack("mes").sort_index()
    if tabela.isna().any().any():
        raise ValueError("O teste com dependência exige todos os meses em todos os anos.")
    x = tabela.to_numpy(dtype=float)  # anos × meses
    n, c = x.shape
    s = sum(_s_e_var(x[:, i])[0] for i in range(c))
    postos = [_postos(x[:, i]) for i in range(c)]
    gama = np.empty((c, c))
    for i in range(c):
        for j in range(i + 1):
            k = _k_concordancia(x[:, i], x[:, j])
            gama[i, j] = gama[j, i] = (k + 4 * float((postos[i] * postos[j]).sum()) - n * (n + 1) ** 2) / 3
    var = float(gama.sum())
    z, p = _z_p(s, var)
    return {"S": s, "var_S": var, "Z": z, "p": p,
            "var_S_independente": float(sum(_s_e_var(x[:, i])[1] for i in range(c)))}


def theil_sen_sazonal_ic(mensal: pd.Series, nivel: float = 0.95, dependencia: bool = False) -> dict:
    """Inclinação de Theil-Sen sazonal (mediana das inclinações dentro de cada mês, em
    internações por mês, por ano) com intervalo pelo método de Sen usando a variância do teste
    sazonal: a de Hirsch et al. (1982), que supõe independência, ou a de Hirsch e Slack (1984)."""
    inclinacoes = []
    for _, serie in mensal.groupby(level="mes"):
        anos = serie.index.get_level_values("ano").to_numpy(dtype=float)
        v = serie.to_numpy(dtype=float)
        inclinacoes += [(v[j] - v[i]) / (anos[j] - anos[i])
                        for i in range(len(v)) for j in range(i + 1, len(v))]
    inc = np.sort(inclinacoes)
    var = (mann_kendall_sazonal_dependencia(mensal)["var_S"] if dependencia
           else sum(_s_e_var(serie.to_numpy(dtype=float))[1] for _, serie in mensal.groupby(level="mes")))
    z = _z_bicaudal(nivel)
    nt = len(inc)
    ru = min(int(np.round((nt + z * math.sqrt(var)) / 2.0)) + 1, nt) - 1
    rl = max(int(np.round((nt - z * math.sqrt(var)) / 2.0)), 1) - 1
    return {"inclinacao": float(np.median(inc)), "ic_inf": float(inc[rl]), "ic_sup": float(inc[ru]),
            "nivel": nivel}


def holm(pvalores: dict) -> dict:
    """Ajuste de Holm (1979) para uma família de testes: {nome: p} -> {nome: p ajustado}."""
    itens = sorted(pvalores.items(), key=lambda kv: kv[1])
    m = len(itens)
    ajustado, maximo = {}, 0.0
    for i, (nome, p) in enumerate(itens):
        maximo = max(maximo, min(1.0, (m - i) * p))
        ajustado[nome] = maximo
    return ajustado


# ── Dias com contagem elevada: detalhes e diagnóstico ─────────────────────────
def p_cauda_poisson(k: int, lam: float) -> float:
    """P(X >= k) com X ~ Poisson(lam)."""
    if k <= 0:
        return 1.0
    if lam <= 0:
        return 0.0
    termo, acumulada = math.exp(-lam), 0.0
    for i in range(k):
        acumulada += termo
        termo *= lam / (i + 1)
    return max(0.0, 1.0 - acumulada)


def sinalizacoes_esperadas_ao_acaso(serie: pd.Series, alfa: float = 0.01) -> float:
    """Quantos dias seriam sinalizados só pelo acaso se as contagens seguissem exatamente o modelo
    (Poisson com a média do mês): soma, em todos os dias, de P(X >= limiar | média do mês).
    Mostra o efeito de testar milhares de dias com o mesmo limiar (multiplicidade)."""
    at = dias_atipicos(serie, alfa)
    total = 0.0
    for lam, k in zip(at["lam"], at["limiar"]):
        total += p_cauda_poisson(int(max(k, 1)), float(lam))
    return total


def dispersao_mensal(serie: pd.Series) -> float:
    """Média, entre os meses (ano × mês), da razão variância/média das contagens diárias.
    Perto de 1 é compatível com Poisson; acima de 1 indica sobredispersão, que faz o limiar de
    Poisson sinalizar dias demais."""
    g = serie.groupby([serie.index.year, serie.index.month])
    media, var = g.mean(), g.var(ddof=1)
    ok = media > 0
    return float((var[ok] / media[ok]).mean())


# ── Comparação entre a série original e a corrigida ───────────────────────────
def comparar_series(original: pd.DataFrame, corrigida: pd.DataFrame) -> dict:
    """Diferenças da série corrigida em relação à original: total, por ano, por mês do calendário
    (jan–dez somando os anos) e por mês de cada ano. Diferença = corrigida - original."""
    o = original.reindex(corrigida.index).fillna(0)
    dif = corrigida - o
    out = {"total": {}, "por_ano": {}, "por_mes_do_ano": {}, "por_mes": {}}
    for g in corrigida.columns:
        to, tc = int(o[g].sum()), int(corrigida[g].sum())
        out["total"][g] = {"original": to, "corrigida": tc, "diferenca": tc - to,
                           "diferenca_pct": (tc - to) / to * 100 if to else float("nan"),
                           "dias_corrigida_menor": int((dif[g] < 0).sum())}
        ao = o[g].groupby(o.index.year).sum()
        ac = corrigida[g].groupby(corrigida.index.year).sum()
        out["por_ano"][g] = pd.DataFrame({"original": ao, "corrigida": ac, "diferenca": ac - ao})
        mo = dif[g].groupby(dif.index.month).sum()
        out["por_mes_do_ano"][g] = mo
        out["por_mes"][g] = pd.DataFrame({
            "original": o[g].groupby([o.index.year, o.index.month]).sum(),
            "corrigida": corrigida[g].groupby([corrigida.index.year, corrigida.index.month]).sum()})
    return out


def anos_dos_extremos(diario: pd.DataFrame) -> dict:
    """Para cada grupo e mês do ano, o ano com a menor e o ano com a maior média diária
    (mesma conta do perfil sazonal, com zeros). Empate: fica o primeiro ano."""
    mensal = diario.groupby([diario.index.year, diario.index.month]).mean()
    mensal.index.names = ["ano", "mes"]
    out = {}
    for g in diario.columns:
        m = mensal[g].unstack("ano")
        out[g] = {"ano_min": [int(m.loc[k].idxmin()) for k in m.index],
                  "ano_max": [int(m.loc[k].idxmax()) for k in m.index]}
    return out
