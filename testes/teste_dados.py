"""Testes da série corrigida, das estatísticas e do dados.json/exportações.

Rode da raiz do repositório:
    python testes/teste_dados.py        (ou: python -m pytest testes/)

Os valores de referência vêm da coleta congelada coleta-2026-12-22 (dados/corrigida/
coleta_versao.json). Se uma nova coleta legítima mudar algum número, o teste vai falhar de
propósito: a diferença precisa ser investigada e documentada (CHANGELOG.md) antes de atualizar
a referência. Os testes não alteram dados.
"""
import csv
import filecmp
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "painel"))
import analise as an  # noqa: E402

GRUPOS = ["resp", "cardio", "diarreicas"]
REF_CORRIGIDA = {"resp": 14291, "cardio": 14254, "diarreicas": 377}
REF_ORIGINAL = {"resp": 13861, "cardio": 12958, "diarreicas": 363}
ANUAIS_CORRIGIDA = {  # dados/corrigida/internacoes_resumo_anual.csv
    "resp": {2015: 1002, 2016: 1171}, "cardio": {2015: 1251, 2016: 1258},
    "diarreicas": {2015: 50, 2016: 35}}

_cache = {}


def serie(nome):
    if nome not in _cache:
        _cache[nome] = an.carregar_serie(os.path.join(RAIZ, "dados", nome))
    return _cache[nome]


def json_painel():
    with open(os.path.join(RAIZ, "docs", "dados.json"), encoding="utf-8") as f:
        return json.load(f)


# ── Totais e série diária ──────────────────────────────────────────────────────
def teste_totais_de_referencia():
    d, o = serie("corrigida"), serie("original")
    assert {g: int(d[g].sum()) for g in GRUPOS} == REF_CORRIGIDA
    assert {g: int(o[g].sum()) for g in GRUPOS} == REF_ORIGINAL
    t = an.totais_anuais(d)
    for g, anos in ANUAIS_CORRIGIDA.items():
        for a, v in anos.items():
            assert t.loc[a, g] == v, (g, a)


def teste_resumo_do_extrator_bate():
    d = serie("corrigida")
    t = an.totais_anuais(d)
    resumo = pd.read_csv(os.path.join(RAIZ, "dados", "corrigida", "internacoes_resumo_anual.csv"),
                         index_col="ano")
    for g in GRUPOS:
        assert (resumo[f"{g}_total"] == t[g]).all(), g
        # coluna do relatório final = série original
        assert (resumo[f"{g}_relatorio"] == an.totais_anuais(serie("original"))[g]).all(), g


def teste_defasagem_bate_com_os_totais_anuais():
    t = an.totais_anuais(serie("corrigida"))
    dfs = pd.read_csv(os.path.join(RAIZ, "dados", "corrigida", "internacoes_defasagem.csv"))
    assert dfs["meses_defasagem"].between(0, 23).all()
    soma = dfs.pivot_table(index="ano_internacao", columns="grupo", values="internacoes",
                           aggfunc="sum", fill_value=0)
    for g in GRUPOS:
        assert (soma[g] == t[g]).all(), g


def teste_diario_publico_sem_faixa_e_mensal_por_faixa():
    d = serie("corrigida")
    pasta = os.path.join(RAIZ, "dados", "corrigida")
    diario = pd.read_csv(os.path.join(pasta, "internacoes_diario.csv"), parse_dates=["data"],
                         index_col="data")
    # o diário público só tem o total de cada grupo, sem faixa etária nem subgrupo
    assert list(diario.columns) == [f"{g}_total" for g in GRUPOS]
    for g in GRUPOS:
        assert (diario[f"{g}_total"].reindex(d.index) == d[g]).all(), g
    faixas = an.carregar_faixas(os.path.join(pasta, "internacoes_mensal_detalhado.csv"))
    assert len(faixas) == 132
    mensal = an.totais_mensais(d)
    for g in GRUPOS:
        assert faixas[f"{g}_total"].values.tolist() == mensal[g].values.tolist(), g
        soma = faixas[[f"{g}_menor5", f"{g}_5a64", f"{g}_65mais", f"{g}_idade_ign"]].sum(axis=1)
        assert (soma == faixas[f"{g}_total"]).all(), g


def teste_dias_zerados_e_calendario():
    d = serie("corrigida")
    assert len(d) == 4018 and d.index[0] == pd.Timestamp("2015-01-01") \
        and d.index[-1] == pd.Timestamp("2025-12-31")
    assert d.index.is_unique and (pd.Series(d.index).diff().dropna() == pd.Timedelta("1D")).all()
    assert (d >= 0).all().all()
    # os CSVs anuais só têm dias com internação; os zeros vêm do preenchimento
    for ano in (2015, 2025):
        csvs = pd.read_csv(os.path.join(RAIZ, "dados", "corrigida", f"botucatu_{ano}.csv"),
                           sep=";", encoding="utf-8-sig")
        assert (csvs["Total_Internacoes_Dia"] > 0).all()
    zeros = {g: int((d[g] == 0).sum()) for g in GRUPOS}
    assert zeros["diarreicas"] > 3500 and zeros["resp"] < 1000, zeros


def teste_anos_bissextos():
    d = serie("corrigida")
    por_ano = pd.Series(1, index=d.index).groupby(d.index.year).sum()
    for a in range(2015, 2026):
        esperado = 366 if a in (2016, 2020, 2024) else 365
        assert por_ano[a] == esperado, a
        fev = d.index[(d.index.year == a) & (d.index.month == 2)]
        assert len(fev) == (29 if esperado == 366 else 28), a


def teste_agregacao_diaria_mensal_anual():
    for nome in ("corrigida", "original"):
        d = serie(nome)
        m, t = an.totais_mensais(d), an.totais_anuais(d)
        assert len(m) == 132 and len(t) == 11
        for g in GRUPOS:
            assert m[g].sum() == t[g].sum() == d[g].sum()
            assert (m[g].groupby(level="ano").sum() == t[g]).all()


def teste_corrigida_nunca_menor_que_original():
    d, o = serie("corrigida"), serie("original").reindex(serie("corrigida").index).fillna(0)
    assert ((d - o) >= 0).all().all()
    comp = an.comparar_series(serie("original"), d)
    assert round(comp["total"]["resp"]["diferenca_pct"], 1) == 3.1
    assert round(comp["total"]["cardio"]["diferenca_pct"], 1) == 10.0
    assert comp["total"]["diarreicas"]["diferenca"] == 14
    # recuperadas concentradas no fim do ano
    for g in GRUPOS:
        rec = comp["por_mes_do_ano"][g]
        assert rec.loc[1:6].sum() == 0 and rec.loc[12] == rec.max(), g


def teste_periodo_e_sensibilidade():
    d = serie("corrigida")
    sub = d[(d.index.year >= 2016) & (d.index.year <= 2024)]
    assert sub["resp"].sum() == an.totais_anuais(d).loc[2016:2024, "resp"].sum()
    sem = d[~d.index.year.isin(an.ANOS_COVID)]
    assert sorted(set(sem.index.year)) == [2015, 2016, 2017, 2018, 2019, 2022, 2023, 2024, 2025]
    j = json_painel()
    for s in ("corrigida",):
        e = j["series"][s]["estatisticas"]
        assert e["completa"]["resp"]["anos"] == list(range(2015, 2026))
        assert 2020 not in e["sem_2020_2021"]["resp"]["anos"] and 2021 not in e["sem_2020_2021"]["resp"]["anos"]
        assert e["sem_2025"]["resp"]["anos"] == list(range(2015, 2025))


# ── Estatísticas ───────────────────────────────────────────────────────────────
def teste_estatisticas_principais():
    t = an.totais_anuais(serie("corrigida"))
    m = an.totais_mensais(serie("corrigida"))
    esp = {"resp": (0.418, 0.0868, 59.86), "cardio": (0.236, 0.3502, 8.0), "diarreicas": (0.036, 0.9378, 0.14)}
    for g, (tau, p, ts) in esp.items():
        mk = an.mann_kendall(t[g].values, t.index.values)
        assert round(mk["tau"], 3) == tau and round(mk["p"], 4) == p and round(mk["theil_sen"], 2) == ts, (g, mk)
    assert an.mann_kendall_sazonal(m["resp"])["p"] < 1e-9
    assert round(an.mann_kendall_sazonal(m["cardio"])["p"], 4) == 0.0059
    sem = t.drop(index=[2020, 2021])
    mk = an.mann_kendall(sem["resp"].values, sem.index.values)
    assert round(mk["p"], 3) == 0.016


def teste_estatisticas_complementares():
    t = an.totais_anuais(serie("corrigida"))
    m = an.totais_mensais(serie("corrigida"))
    ic = an.theil_sen_ic(t["resp"].values, t.index.values)
    assert (round(ic["ic_inf"], 1), round(ic["ic_sup"], 1)) == (-28.0, 99.9)
    assert round(an.correlacao_anos_seguidos(t["resp"].values), 2) == 0.58
    dep = an.mann_kendall_sazonal_dependencia(m["resp"])
    assert round(dep["p"], 4) == 0.0094 and dep["var_S"] > dep["var_S_independente"]
    assert round(an.mann_kendall_sazonal_dependencia(m["cardio"])["p"], 3) == 0.088
    # família do Holm (complementar): 3 anuais + 3 sazonais com dependência (série completa)
    H = json_painel()["series"]["corrigida"]["holm"]
    assert H["resp_sazonal"] == 0.0565 and H["resp_anual"] == 0.4339 and H["cardio_sazonal"] == 0.4339
    # Holm: nunca menor que o p original, e monótono
    h = an.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert h == {"a": 0.03, "c": 0.06, "b": 0.06}
    # Poisson
    assert abs(an.p_cauda_poisson(9, 3.3) - 0.006912) < 1e-6  # scipy.stats.poisson.sf(8, 3.3) and an.limiar_poisson(3.3) == 9
    # série sintética com tendência e sem dependência
    idx = pd.MultiIndex.from_product([range(2010, 2022), range(1, 13)], names=["ano", "mes"])
    rng = np.random.default_rng(3)
    sint = pd.Series([a * 3 + rng.normal(0, 1) for a, _ in idx], index=idx)
    assert an.mann_kendall_sazonal_dependencia(sint)["p"] < 0.001


# ── JSON e exportações ─────────────────────────────────────────────────────────
def teste_formato_do_json():
    j = json_painel()
    assert j["versao_esquema"] == 5 and j["serie_principal"] == "corrigida"
    assert j["versao_dados"] == "coleta-2026-12-22" and j["ultima_competencia"] == "2026-10"
    assert j["cobertura_janela"]["2025"] == 10 and j["cobertura_janela"]["2024"] == 12
    assert len(j["meses"]) == 132 and j["anos"] == list(range(2015, 2026))
    # só a série corrigida; a original entra apenas na comparação entre extratores
    assert list(j["series"]) == ["corrigida"] and "por_ano" in j["comparacao"]
    assert j["estacoes"]["nomes"] == ["Verão", "Outono", "Inverno", "Primavera"]
    S = j["series"]["corrigida"]
    for g in GRUPOS:
        assert len(S["diario"][g]) == 4018 and len(S["mensal"][g]) == 132
        for c in j["cenarios"]:
            e = S["estatisticas"][c][g]
            for k in ("mk", "mk_sazonal", "theil_sen_ic", "mk_sazonal_dependencia", "estacoes",
                      "autocorrelacao_anual", "autocorrelacao_mensal"):
                assert k in e, (c, g, k)
            assert len(e["estacoes"]["media"]) == 4 and len(e["estacoes"]["sem_zeros"]) == 4
        for el in S["elevados"][g]:
            assert len(el) == 5 and el[1] >= el[3]


def teste_estacoes_do_relatorio():
    """Datas do painel do relatório final; o verão do ano civil reúne jan–mar e dez."""
    idx = pd.to_datetime(["2015-03-19", "2015-03-20", "2015-06-20", "2015-06-21", "2015-09-21",
                          "2015-09-22", "2015-12-20", "2015-12-21", "2016-02-29"])
    assert an.estacao(idx).tolist() == [0, 1, 1, 2, 2, 3, 3, 0, 0]
    d = serie("corrigida")
    p = an.perfil_estacoes(d)
    est = an.estacao(d.index)
    for g in GRUPOS:
        # média ponderada pelos dias de cada estação = média diária da série toda
        n = np.bincount(est, minlength=4)
        assert abs(sum(m * k for m, k in zip(p[g]["media"], n)) / n.sum() - d[g].mean()) < 1e-9
        assert all(lo <= m <= hi for lo, m, hi in zip(p[g]["min"], p[g]["media"], p[g]["max"]))
    assert np.bincount(est).tolist() == [982, 1023, 1023, 990]
    # respiratórias: maior média no outono, como no relatório final
    assert int(np.argmax(p["resp"]["media"])) == 1


def teste_json_bate_com_os_dados():
    j = json_painel()
    d = serie("corrigida")
    for g in GRUPOS:
        assert j["series"]["corrigida"]["diario"][g] == d[g].tolist()
        assert sum(j["series"]["corrigida"]["mensal"][g]) == int(d[g].sum())
    assert {g: sum(j["series"]["corrigida"]["diario"][g]) for g in GRUPOS} == REF_CORRIGIDA
    o = serie("original")
    for g in GRUPOS:
        assert sum(j["comparacao"]["por_ano"][g]["original"]) == int(o[g].sum())


def ler_csv(nome):
    with open(os.path.join(RAIZ, "docs", "exportacoes", nome), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def teste_exportacoes_batem_com_o_json():
    j = json_painel()
    col = {"resp": "respiratorias", "cardio": "cardiovasculares", "diarreicas": "diarreicas"}
    dia = ler_csv("internacoes_diarias.csv")
    assert len(dia) == 4018 and "serie" not in dia[0]
    for g in GRUPOS:
        assert [int(x[col[g]]) for x in dia] == j["series"]["corrigida"]["diario"][g]
    mes = ler_csv("internacoes_mensais.csv")
    for g in GRUPOS:
        assert [int(x[col[g]]) for x in mes] == j["series"]["corrigida"]["mensal"][g]
    ano = ler_csv("internacoes_anuais.csv")
    assert sum(int(x["respiratorias"]) for x in ano) == REF_CORRIGIDA["resp"]
    saz = ler_csv("sazonalidade.csv")
    assert {x["estacao"] for x in saz} == {"Verão", "Outono", "Inverno", "Primavera"}
    est = ler_csv("estatisticas.csv")
    linha = [x for x in est if x["cenario"] == "completa"
             and x["grupo"] == "resp" and x["teste"] == "Mann-Kendall anual"][0]
    assert float(linha["ic95_inf"]) == -28.0 and float(linha["p"]) == j["series"]["corrigida"]["estatisticas"]["completa"]["resp"]["mk"]["p"]
    assert linha["tipo"] == "principal"
    comp = ler_csv("comparacao_extratores.csv")
    assert sum(int(x["diferenca"]) for x in comp if x["grupo"] == "cardio") == 1296


def teste_tabnet_bate_com_os_totais():
    a = pd.read_csv(os.path.join(RAIZ, "docs", "exportacoes", "internacoes_anuais.csv")).set_index("ano")
    nomes = {"resp": "respiratorias", "cardio": "cardiovasculares", "diarreicas": "diarreicas"}
    t = pd.read_csv(os.path.join(RAIZ, "validacao", "comparacao_tabnet.csv"))
    assert len(t) == 33 and t.tabnet.sum() == 28949 and t.pipeline.sum() == 28922
    assert (t.pipeline - t.tabnet == t.diferenca).all() and (t.diferenca == 0).sum() == 17
    assert t.diferenca.between(-5, 0).all()
    assert all(a.loc[r.ano, nomes[r.grupo]] == r.pipeline for r in t.itertuples())


def teste_taxas_por_100mil():
    pasta = os.path.join(RAIZ, "dados", "populacao")
    a = pd.read_csv(os.path.join(RAIZ, "docs", "exportacoes", "internacoes_anuais.csv")).set_index("ano")
    p = pd.read_csv(os.path.join(pasta, "populacao_ibge.csv")).set_index("ano").populacao
    x = pd.read_csv(os.path.join(pasta, "taxas_por_100mil.csv")).set_index("ano")
    assert list(x.index) == list(range(2015, 2026)) and p[2023] == (p[2022] + p[2024]) / 2
    assert np.allclose(x, a[x.columns].div(p, axis=0) * 1e5, atol=0.051)
    media = lambda g, i, f: a.loc[i:f, g].sum() / p.loc[i:f].sum() * 1e5  # noqa: E731
    assert round(media("respiratorias", 2015, 2019), 1) == 823.4
    assert round(media("respiratorias", 2022, 2025), 1) == 1125.7


def teste_geracao_deterministica():
    with tempfile.TemporaryDirectory() as tmp:
        for k in (1, 2):
            subprocess.run([sys.executable, os.path.join(RAIZ, "painel", "gerar_dados_html.py"),
                            "--saida", os.path.join(tmp, f"dados{k}.json"),
                            "--exportacoes", os.path.join(tmp, f"exp{k}")],
                           check=True, capture_output=True)
        assert filecmp.cmp(os.path.join(tmp, "dados1.json"), os.path.join(tmp, "dados2.json"), shallow=False)
        assert filecmp.cmp(os.path.join(tmp, "dados1.json"), os.path.join(RAIZ, "docs", "dados.json"),
                           shallow=False), "docs/dados.json desatualizado: rode painel/gerar_dados_html.py"
        for nome in os.listdir(os.path.join(tmp, "exp1")):
            assert filecmp.cmp(os.path.join(tmp, "exp1", nome), os.path.join(RAIZ, "docs", "exportacoes", nome),
                               shallow=False), nome


if __name__ == "__main__":
    testes = [(n, f) for n, f in sorted(globals().items()) if n.startswith("teste_") and callable(f)]
    for nome, f in testes:
        f()
        print(f"{nome}: ok")
    print(f"\n{len(testes)} testes passaram.")
