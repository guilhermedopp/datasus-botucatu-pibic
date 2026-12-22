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
    """Pasta da série original: dados/original/ se tiver CSVs; senão a própria pasta do
    painel (no repositório, os CSVs ficam ao lado do dashboard.py)."""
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
    """Lê internacoes_diario.csv do extrator novo (colunas resp_menor5, cardio_65mais...)."""
    if not os.path.exists(caminho):
        return None
    return pd.read_csv(caminho, parse_dates=["data"]).set_index("data")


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
