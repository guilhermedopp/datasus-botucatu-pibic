"""Testes do painel. Rode da raiz do repositório:  python painel/teste_painel.py
1) confere as funções de análise (inclusive contra os números do relatório final);
2) abre o painel sem navegador (streamlit.testing) e verifica que nenhuma aba dá erro,
   com os dados atuais e com uma série corrigida + idade + população inventadas."""
import glob
import os
import shutil
import tempfile

import numpy as np
import pandas as pd

import analise as an

BASE = os.path.dirname(os.path.abspath(__file__))  # painel/
RAIZ = os.path.dirname(BASE)                        # raiz do repositório


def teste_funcoes():
    # Poisson: média 3,3/dia -> limiar 9 (P(X>=9) < 1%, P(X>=8) > 1%)
    assert an.limiar_poisson(3.3) == 9
    assert an.limiar_poisson(0.05) == 2 and an.limiar_poisson(0) == 1

    d = an.carregar_serie(an.pasta_original(RAIZ))
    assert len(d) == 4018 and (d >= 0).all().all()
    t = an.totais_anuais(d)
    # Tabela 1 do relatório
    assert t.loc[2015, "resp"] == 992 and t.loc[2025, "cardio"] == 1415 and t.loc[2024, "diarreicas"] == 63
    # Mann-Kendall e Theil-Sen iguais aos do relatório
    mk = an.mann_kendall(t["resp"].values, t.index.values)
    assert round(mk["tau"], 3) == 0.418 and round(mk["p"], 3) == 0.087 and round(mk["theil_sen"], 1) == 56.8
    mk = an.mann_kendall(t["cardio"].values, t.index.values)
    assert round(mk["tau"], 3) == 0.164 and round(mk["p"], 2) == 0.53
    # perfil com zeros: diarreicas perto de 0,1/dia, não 1,0
    p = an.perfil_sazonal(d)
    assert p[("diarreicas", "media")].max() < 0.2
    assert an.perfil_sem_zeros(d)["diarreicas"].min() >= 1.0
    # série crescente tem tendência; constante não
    assert an.mann_kendall(np.arange(10))["p"] < 0.01
    assert an.mann_kendall(np.ones(10))["p"] == 1.0
    idx = pd.MultiIndex.from_product([range(2015, 2025), range(1, 13)], names=["ano", "mes"])
    m = pd.Series([a * 2 + mes for a, mes in idx], index=idx)
    saz = an.mann_kendall_sazonal(m)
    assert saz["p"] < 0.001 and saz["theil_sen"] == 2.0
    print("funções: ok")


def dados_inventados(pasta):
    """Série corrigida, idade e população inventadas (só para testar o painel)."""
    rng = np.random.default_rng(1)
    datas = pd.date_range("2015-01-01", "2025-12-31")
    cor = os.path.join(pasta, "dados", "corrigida")
    os.makedirs(cor, exist_ok=True)
    diario = pd.DataFrame(index=datas)
    diario.index.name = "data"
    for g, lam in (("resp", 3.5), ("cardio", 3.3), ("diarreicas", 0.1)):
        for f, frac in (("menor5", 0.3), ("5a64", 0.4), ("65mais", 0.3)):
            diario[f"{g}_{f}"] = rng.poisson(lam * frac, len(datas))
        diario[f"{g}_idade_ign"] = 0
        diario[f"{g}_total"] = diario[[f"{g}_menor5", f"{g}_5a64", f"{g}_65mais"]].sum(axis=1)
    diario[[f"{g}_total" for g in an.GRUPOS]].to_csv(os.path.join(cor, "internacoes_diario.csv"))
    mensal = diario.groupby(diario.index.to_period("M")).sum()
    mensal.index = mensal.index.astype(str)
    mensal.index.name = "mes"
    mensal.to_csv(os.path.join(cor, "internacoes_mensal_detalhado.csv"))
    longo = (diario[[f"{g}_total" for g in an.GRUPOS]]
             .rename(columns={f"{g}_total": n for g, n in an.GRUPOS.items()})
             .rename_axis("DATA_EXATA").reset_index()
             .melt(id_vars="DATA_EXATA", var_name="GRUPO_DOENCA", value_name="Total_Internacoes_Dia"))
    longo = longo[longo["Total_Internacoes_Dia"] > 0]
    for ano, parte in longo.groupby(longo["DATA_EXATA"].dt.year):
        parte.assign(DATA_EXATA=parte["DATA_EXATA"].dt.strftime("%Y-%m-%d")).to_csv(
            os.path.join(cor, f"botucatu_{ano}.csv"), sep=";", index=False, encoding="utf-8-sig")
    pop = [{"ano": a, "faixa": f, "populacao": n}
           for a in range(2015, 2026)
           for f, n in (("menor5", 9000), ("5a64", 110000), ("65mais", 20000), ("total", 139000))]
    pd.DataFrame(pop).to_csv(os.path.join(pasta, "dados", "populacao_botucatu.csv"), sep=";", index=False)
    tx = an.taxas_por_faixa(diario, pd.DataFrame(pop), "resp")
    assert tx["taxa_100mil"].notna().all()


def rodar_app(pasta, serie=None):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(pasta, "dashboard.py"), default_timeout=180)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    if serie is not None:
        at.get_by_key("serie").set_value(serie).run()
        assert not at.exception, [e.value for e in at.exception]
    # filtros: período, sem COVID, ano do calendário, uma doença só e de volta às três
    at.get_by_key("periodo").set_value((2016, 2024)).run()
    at.get_by_key("covid").set_value(True).run()
    at.get_by_key("ano_cal").set_value(2018).run()
    assert not at.exception, [e.value for e in at.exception]
    at.get_by_key("grupos").set_value(["cardio"]).run()
    assert not at.exception, [e.value for e in at.exception]
    at.get_by_key("grupos").set_value(["resp", "cardio", "diarreicas"]).run()
    at.get_by_key("nivel").set_value("Por dia").run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.metric) >= 3
    return at


def teste_app():
    at = rodar_app(BASE)
    textos = " ".join(i.value for i in at.info)
    assert "populacao_botucatu.csv" in textos  # aba de taxas explica o que falta
    print("painel com os dados atuais: ok")

    with tempfile.TemporaryDirectory() as tmp:
        for arq in ("dashboard.py", "analise.py"):
            os.makedirs(os.path.join(tmp, "painel"), exist_ok=True)
            shutil.copy(os.path.join(BASE, arq), os.path.join(tmp, "painel"))
        os.makedirs(os.path.join(tmp, "dados", "original"))
        for csv in glob.glob(os.path.join(an.pasta_original(RAIZ), "botucatu_*.csv")):
            shutil.copy(csv, os.path.join(tmp, "dados", "original"))
        dados_inventados(tmp)
        at = rodar_app(os.path.join(tmp, "painel"), serie="Corrigida")
        assert not at.info or all("populacao_botucatu.csv" not in i.value for i in at.info)
    print("painel com série corrigida, idade e população (inventadas): ok")


if __name__ == "__main__":
    teste_funcoes()
    teste_app()
    print("\nTodos os testes passaram.")
