"""Testes da leitura dos arquivos do INMET (clima/baixar_inmet.py) com arquivos INVENTADOS,
nos dois formatos dos dados históricos (até 2018 e a partir de 2019) e no BDMEP."""
import json
import os
import sys
import tempfile
import zipfile

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "clima"))
import baixar_inmet as bi  # noqa: E402

CAB = ("REGIAO:;SE\nUF:;SP\nESTACAO:;{nome}\nCODIGO (WMO):;{cod}\nLATITUDE:;{lat}\nLONGITUDE:;{lon}\n"
       "ALTITUDE:;780\nDATA DE FUNDACAO:;01/01/10\n")


def arquivo(cod, nome, lat, lon, dias, novo, tmax_dia):
    if novo:
        col = ("Data;Hora UTC;PRECIPITAÇÃO TOTAL, HORÁRIO (mm);TEMPERATURA DO AR - BULBO SECO, HORARIA (°C);"
               "TEMPERATURA MÁXIMA NA HORA ANT. (AUT) (°C);TEMPERATURA MÍNIMA NA HORA ANT. (AUT) (°C);\n")
    else:
        col = ("DATA (YYYY-MM-DD);HORA (UTC);PRECIPITAÇÃO TOTAL, HORÁRIO (mm);TEMPERATURA DO AR - BULBO SECO, HORARIA (°C);"
               "TEMPERATURA MÁXIMA NA HORA ANT. (AUT) (°C);TEMPERATURA MÍNIMA NA HORA ANT. (AUT) (°C);\n")
    linhas = []
    for d in dias:
        for h in range(24):
            utc = pd.Timestamp(d) + pd.Timedelta(hours=h + 3)        # horas do dia local
            local_h = h
            t = 20 + (tmax_dia(d) - 20) * max(0.0, 1 - abs(local_h - 15) / 9)
            data = utc.strftime("%Y/%m/%d") if novo else utc.strftime("%Y-%m-%d")
            hora = utc.strftime("%H00 UTC") if novo else utc.strftime("%H:00")
            v = lambda x: f"{x:.1f}".replace(".", ",")  # noqa: E731
            linhas.append(f"{data};{hora};0;{v(t)};{v(t + 0.2)};{v(t - 0.3)};")
    return (CAB.format(nome=nome, cod=cod, lat=lat, lon=lon) + col + "\n".join(linhas) + "\n").encode("latin-1")


def teste_le_os_dois_formatos_e_faz_o_dia_local():
    for novo in (False, True):
        txt = arquivo("A999", "TESTE", "-22,9", "-48,4", ["2018-12-31", "2019-01-01"], novo,
                      lambda d: 33.0 if d == "2019-01-01" else 28.0).decode("latin-1")
        d = bi.diario(bi.ler_horario(txt))
        assert bi.ler_cabecalho(txt)["codigo"] == "A999"
        assert abs(d.loc["2019-01-01", "tmax"] - 33.2) < 1e-9 and abs(d.loc["2018-12-31", "tmax"] - 28.2) < 1e-9
        assert d.loc["2019-01-01", "horas_validas"] == 24


def teste_dia_com_poucas_horas_fica_sem_valor():
    txt = arquivo("A999", "T", "-22,9", "-48,4", ["2020-03-01"], True, lambda d: 30.0).decode("latin-1")
    h = bi.ler_horario(txt)
    h.loc[h.index[:8], ["temp", "tmax_h", "tmin_h"]] = np.nan                 # 8 horas faltando
    d = bi.diario(h)
    assert np.isnan(d.loc["2020-03-01", "tmax"]) and d.loc["2020-03-01", "horas_validas"] == 16


def teste_preenchimento_com_desvio_do_mes():
    idx = pd.date_range("2020-01-01", "2020-02-29")
    p = pd.DataFrame({"tmax": 30.0, "tmin": 18.0, "horas_validas": 24}, index=idx)
    s = pd.DataFrame({"tmax": 28.0, "tmin": 17.0, "horas_validas": 24}, index=idx)
    s.loc[idx.month == 2, "tmax"] = 27.0
    p.loc["2020-01-10", "tmax"] = np.nan
    p.loc["2020-02-10", "tmax"] = np.nan
    out, desvio = bi.preencher(p, s)
    assert desvio == {1: 2.0, 2: 3.0}
    assert out.loc["2020-01-10", "tmax"] == 30.0 and out.loc["2020-02-10", "tmax"] == 30.0
    assert out.loc["2020-01-10", "fonte_tmax"] == "preenchida" and out.loc["2020-01-11", "fonte_tmax"] == "principal"


def teste_fluxo_completo_com_zips_inventados():
    with tempfile.TemporaryDirectory() as tmp:
        zips = os.path.join(tmp, "zips")
        os.makedirs(zips)
        for ano in bi.ANOS:
            dias = [f"{ano}-01-0{k}" for k in range(1, 4)]
            with zipfile.ZipFile(os.path.join(zips, f"{ano}.zip"), "w") as z:
                z.writestr(f"INMET_SE_SP_A999_PERTO_{ano}.CSV",
                           arquivo("A999", "PERTO", "-22,90", "-48,45", dias, ano >= 2019, lambda d: 31.0))
                z.writestr(f"INMET_SE_SP_A998_LONGE_{ano}.CSV",
                           arquivo("A998", "LONGE", "-23,50", "-48,90", dias, ano >= 2019, lambda d: 29.0))
        velho = (bi.PASTA_ZIPS, bi.PASTA_SAIDA, sys.argv)
        try:
            bi.PASTA_ZIPS, bi.PASTA_SAIDA = zips, os.path.join(tmp, "saida")
            sys.argv = ["baixar_inmet.py", "--estacao", "auto", "--preencher"]
            bi.main()
        finally:
            bi.PASTA_ZIPS, bi.PASTA_SAIDA, sys.argv = velho
        t = pd.read_csv(os.path.join(tmp, "saida", "temperatura_diaria.csv"), parse_dates=["data"], index_col="data")
        with open(os.path.join(tmp, "saida", "clima_versao.json"), encoding="utf-8") as f:
            v = json.load(f)
        assert v["estacao"]["codigo"] == "A999" and v["preenchimento"]["estacao"] == "A998"
        assert len(t) == len(pd.date_range("2014-01-01", "2025-12-31"))
        assert abs(t.loc["2020-01-02", "tmax"] - 31.2) < 1e-9 and t.loc["2020-01-02", "fonte_tmax"] == "principal"
        assert t.loc["2020-05-01", "fonte_tmax"] == "sem_dado"
        assert len(v["arquivos"]) == 12
        todas = pd.read_csv(os.path.join(tmp, "saida", "tmax_estacoes_proximas.csv"), index_col="data")
        assert list(todas.columns) == ["A999", "A998"] and abs(todas.loc["2020-01-02", "A998"] - 29.2) < 1e-9


def teste_padrao_nao_preenche():
    import inspect
    fonte = inspect.getsource(bi.main)
    assert "a.preencher and not a.sem_preenchimento" in fonte


def teste_le_bdmep():
    with tempfile.TemporaryDirectory() as tmp:
        arq = os.path.join(tmp, "bdmep.csv")
        with open(arq, "w", encoding="latin-1") as f:
            f.write("Nome: BOTUCATU\nCodigo Estacao: 83000\nLatitude: -22.88\nLongitude: -48.44\n"
                    "Situacao: Operante\nPeriodo solicitado dos dados: 01/01/2014 a 31/12/2025\n\n"
                    "Data Medicao;TEMPERATURA MAXIMA, DIARIA(°C);TEMPERATURA MINIMA, DIARIA(°C);\n"
                    "2015-01-01;31,4;19,0;\n2015-01-02;null;18,2;\n2015-01-03;29,9;17,5;\n")
        d, meta = bi.ler_bdmep(arq)
        assert meta["codigo"] == "83000" and d.loc["2015-01-01", "tmax"] == 31.4
        assert np.isnan(d.loc["2015-01-02", "tmax"]) and d.loc["2015-01-03", "tmin"] == 17.5
