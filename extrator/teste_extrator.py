"""Testes do extrator com dados inventados (não baixa nada).
Rode da raiz do repositório:  python extrator/teste_extrator.py"""
import os
import sys
import tempfile

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extrator as passo1  # noqa: E402


def teste_internacoes():
    linhas = [
        # N_AIH, IDENT, MUNIC, IDADE, COD, DT_INTER, DIAG, SEXO, arquivo
        ("1", "1", "350750", "2", "4", "20150101", "J189", "1", "RDSP1501.dbc"),   # menor5, pneumonia
        ("2", "1", "350750", "40", "4", "20150101", "J450", "3", "RDSP1501.dbc"),  # 5a64, crônica
        ("3", "1", "350750", "70", "4", "20150102", "J441", "1", "RDSP1501.dbc"),  # 65+
        ("4", "1", "350750", "5", "3", "20150102", "J21", "1", "RDSP1501.dbc"),    # 5 meses -> menor5
        ("5", "1", "350750", "3", "5", "20150103", "J00", "1", "RDSP1501.dbc"),    # 103 anos -> 65+
        ("6", "5", "350750", "70", "4", "20150103", "J441", "1", "RDSP1502.dbc"),  # longa permanência: sai
        ("1", "1", "350750", "2", "4", "20150101", "J189", "1", "RDSP1503.dbc"),   # AIH repetida: sai
        ("7", "1", "350750", "50", "4", "20141231", "J00", "1", "RDSP1501.dbc"),   # fora do período: sai
        ("8", "1", "350750", "", "", "20150103", "J06", "1", "RDSP1501.dbc"),      # idade ignorada
        # cardiovasculares e diarreicas
        ("10", "1", "350750", "80", "4", "20151231", "I219", "1", "RDSP1602.dbc"),  # dez/2015 faturada em 2016: entra
        ("11", "1", "350750", "60", "4", "20150101", "I10", "3", "RDSP1501.dbc"),   # 5a64, hipertensiva
        ("12", "1", "350750", "70", "4", "20150102", "I64", "1", "RDSP1501.dbc"),   # 65+, cerebrovascular
        ("13", "1", "350750", "1", "4", "20150101", "A09", "1", "RDSP1501.dbc"),    # menor5, diarreica
        ("14", "1", "350750", "30", "4", "20150101", "A150", "1", "RDSP1501.dbc"),  # A15 (tuberculose): fora
        ("15", "1", "350750", "30", "4", "20150101", "K297", "1", "RDSP1501.dbc"),  # fora dos grupos
        ("16", "1", "350750", "30", "4", "20150101", "B01", "1", "RDSP1501.dbc"),   # fora dos grupos
    ]
    df = pd.DataFrame(linhas, columns=passo1.COLUNAS + ["arquivo"])
    reg, log = passo1.limpar(df)
    assert log == {"lidos_3_grupos": 13, "sem_longa_permanencia": 12, "sem_aih_repetida": 11,
                   "data_invalida": 0, "dentro_do_periodo": 10}, log
    d = passo1.serie_diaria(reg)
    assert len(d) == 4018  # 2015-01-01 a 2025-12-31
    assert d.loc["2015-01-01", ["resp_total", "resp_menor5", "resp_5a64"]].tolist() == [2, 1, 1]
    assert d.loc["2015-01-02", ["resp_menor5", "resp_65mais"]].tolist() == [1, 1]
    assert d.loc["2015-01-03", ["resp_65mais", "resp_idade_ign"]].tolist() == [1, 1]
    assert d.loc["2015-01-01", "resp_influenza_pneumonia"] == 1
    assert d.loc["2015-01-02", "resp_outras_iras_inferiores"] == 1
    assert d.loc["2015-01-03", "resp_iras_superiores"] == 2
    assert d["resp_total"].sum() == 6
    assert d.loc["2015-12-31", ["cardio_total", "cardio_65mais", "cardio_isquemicas"]].tolist() == [1, 1, 1]
    assert d.loc["2015-01-01", ["cardio_total", "cardio_5a64", "cardio_hipertensivas"]].tolist() == [1, 1, 1]
    assert d.loc["2015-01-02", "cardio_cerebrovasculares"] == 1
    assert d.loc["2015-01-01", ["diarreicas_total", "diarreicas_menor5"]].tolist() == [1, 1]
    assert d["cardio_total"].sum() == 3 and d["diarreicas_total"].sum() == 1
    assert (d.loc["2015-06-01"] == 0).all()  # dia sem internação vira zero
    anual = passo1.resumo(d, reg)
    assert anual.loc[2015, "cardio_dezembro"] == 1
    with tempfile.TemporaryDirectory() as tmp:
        passo1.formato_repositorio(d, tmp)
        r = pd.read_csv(os.path.join(tmp, "botucatu_2015.csv"), sep=";", encoding="utf-8-sig")
        assert list(r.columns) == ["DATA_EXATA", "GRUPO_DOENCA", "Total_Internacoes_Dia"]
        assert r["Total_Internacoes_Dia"].sum() == 10 and (r["Total_Internacoes_Dia"] > 0).all()
        assert set(r["GRUPO_DOENCA"]) == {nome for nome, _ in passo1.GRUPOS.values()}
    print("internações: ok")


def teste_faltando():
    passo1.conferir_faltando([(2027, 1)], permitir=False)  # depois do período: só avisa
    try:
        passo1.conferir_faltando([(2019, 5)], permitir=False)
        raise AssertionError("deveria parar")
    except SystemExit:
        pass
    passo1.conferir_faltando([(2019, 5)], permitir=True)
    print("arquivos faltando: ok")


def teste_janela_e_defasagem():
    nomes = [passo1.nome_arquivo(a, m) for a, m in passo1.competencias()]
    assert passo1.competencia_do_arquivo("RDSP2510.dbc") == (2025, 10)
    cob = passo1.cobertura_da_janela(nomes)
    assert all(c["completa"] for c in cob.values())
    # coleta de 22/12/2026: arquivos até RDSP2610 (faltam 2611 e 2612)
    cob = passo1.cobertura_da_janela([n for n in nomes if n < "RDSP2611.dbc"])
    assert cob["2025"]["meses_lidos"] == 10 and not cob["2025"]["completa"]
    assert cob["2025"]["ultima_competencia_lida"] == "2026-10"
    assert cob["2024"]["completa"] and cob["2024"]["meses_lidos"] == 12
    try:
        passo1.conferir_janela(cob, aceitar=False)
        raise AssertionError("deveria parar")
    except SystemExit:
        pass
    passo1.conferir_janela(cob, aceitar=True)
    df = pd.DataFrame({"grupo": ["resp", "resp", "cardio"],
                       "data": pd.to_datetime(["2015-12-30", "2015-12-31", "2015-03-01"]),
                       "arquivo": ["RDSP1512.dbc", "RDSP1602.dbc", "RDSP1503.dbc"]})
    dfs = passo1.defasagem(df).set_index(["grupo", "ano_internacao", "meses_defasagem"])["internacoes"]
    assert dfs[("resp", 2015, 0)] == 1 and dfs[("resp", 2015, 2)] == 1 and dfs[("cardio", 2015, 0)] == 1
    print("janela posterior e defasagem: ok")


if __name__ == "__main__":
    teste_internacoes()
    teste_faltando()
    teste_janela_e_defasagem()
    print("\nTodos os testes do extrator passaram.")
