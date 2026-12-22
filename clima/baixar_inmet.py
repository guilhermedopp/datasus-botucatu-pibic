"""Temperatura máxima diária de Botucatu/SP a partir das estações do INMET.

Duas entradas possíveis:

1) Estações automáticas (padrão). Baixa os pacotes anuais de dados históricos do INMET
   (https://portal.inmet.gov.br/uploads/dadoshistoricos/AAAA.zip), de 2014 a 2025, lê o
   cabeçalho de cada estação para pegar as coordenadas e ordena as estações pela distância
   até Botucatu. A principal é a A705 Bauru; a mais próxima depois dela serve para
   preencher dias sem dado (ver abaixo). 2014 entra só para as defasagens e para ondas que
   começam em dezembro de 2014; a análise usa 2015–2025.

       python clima/baixar_inmet.py

   Se você já baixou os zips, ponha em dados_brutos/inmet/ (AAAA.zip) e o script não baixa de
   novo. A principal é a A705 Bauru (ver documentacao/FALHA_ESTACAO_INMET.md); para outra
   estação: --estacao A7xx; para a regra da mais próxima com boa cobertura: --estacao auto.

2) Arquivo diário exportado do BDMEP (https://bdmep.inmet.gov.br), por exemplo de uma estação
   convencional. Precisa ter a data e a temperatura máxima diária:

       python clima/baixar_inmet.py --bdmep caminho/do/arquivo.csv

Saídas em dados/clima/:
  temperatura_diaria.csv   data, tmax, tmin, horas_validas, fonte_tmax (principal | preenchida |
                           sem_dado), estacao
  estacoes.csv             estações mais próximas, distância, cobertura de tmax 2015–2025
  clima_versao.json        estação usada, arquivos lidos (SHA-256), data da geração, cobertura
  tmax_estacoes_proximas.csv  máxima diária das 6 estações mais próximas, sem preenchimento

Temperatura máxima diária (estações automáticas): máximo de "TEMPERATURA MÁXIMA NA HORA ANT."
nas horas do dia local (UTC−3); se essa coluna faltar, máximo da temperatura horária. O dia só
recebe valor com pelo menos MIN_HORAS horas válidas.

Preenchimento (desligado por padrão: a orientação decidiu usar só os dados de Bauru, 22/12/2026):
com --preencher, dia sem valor na principal recebe o valor da segunda estação mais o desvio médio
entre as duas naquele mês do ano (calculado nos dias em que as duas têm dado), e fica marcado
como "preenchida".
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import unicodedata
import urllib.request
import zipfile

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "extrator"))
import comum  # noqa: E402

URL = "https://portal.inmet.gov.br/uploads/dadoshistoricos/{ano}.zip"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
ANOS = range(2014, 2026)
MIN_HORAS = 18
COBERTURA_MINIMA = 0.70   # fração de dias com tmax em 2015–2025 para uma estação ser principal
# A741 Barra Bonita (a mais próxima) não tem dado de 25/05/2020 a 26/04/2022; Bauru tem 96,6% dos dias.
# Ver documentacao/FALHA_ESTACAO_INMET.md. "auto" volta à regra da mais próxima com boa cobertura.
ESTACAO_PADRAO = "A705"
PASTA_ZIPS = os.path.join(comum.PASTA_BRUTOS, "inmet")
PASTA_SAIDA = os.path.join(RAIZ, "dados", "clima")


def sem_acento(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def baixar(ano):
    os.makedirs(PASTA_ZIPS, exist_ok=True)
    destino = os.path.join(PASTA_ZIPS, f"{ano}.zip")
    if os.path.exists(destino) and zipfile.is_zipfile(destino):
        return destino
    tmp = destino + ".parcial"
    for tentativa in range(1, 4):
        print(f"Baixando INMET {ano}… (tentativa {tentativa})")
        # o portal do INMET derruba a conexão sem um User-Agent de navegador
        req = urllib.request.Request(URL.format(ano=ano), headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req) as r, open(tmp, "wb") as f:
                esperado = int(r.headers.get("Content-Length") or 0)
                for bloco in iter(lambda: r.read(1 << 20), b""):
                    f.write(bloco)
        except OSError as e:
            print(f"  falhou: {e}")
            continue
        # o servidor às vezes fecha a conexão no meio sem erro
        if (not esperado or os.path.getsize(tmp) == esperado) and zipfile.is_zipfile(tmp):
            os.replace(tmp, destino)
            return destino
        print(f"  arquivo incompleto ({os.path.getsize(tmp)} de {esperado} bytes)")
    raise SystemExit(f"Não consegui baixar {ano}.zip inteiro; tente de novo mais tarde.")


def ler_cabecalho(texto):
    """Lê as 8 linhas de metadados de um CSV horário do INMET."""
    meta = {}
    for linha in texto.splitlines()[:8]:
        if ":" in linha:
            chave, _, valor = linha.partition(";")
            meta[sem_acento(chave.strip().rstrip(":"))] = valor.strip()
    num = lambda v: float(v.replace(",", ".")) if v else float("nan")  # noqa: E731
    return {"estacao": meta.get("ESTACAO", ""), "codigo": meta.get("CODIGO (WMO)", ""),
            "uf": meta.get("UF", ""), "lat": num(meta.get("LATITUDE", "")),
            "lon": num(meta.get("LONGITUDE", "")), "altitude_m": num(meta.get("ALTITUDE", ""))}


def _coluna(cols, *termos, evitar=()):
    for c in cols:
        u = sem_acento(c)
        if all(t in u for t in termos) and not any(e in u for e in evitar):
            return c
    return None


def ler_horario(texto):
    """CSV horário do INMET (formatos antigo e novo) -> DataFrame com hora UTC, temp e tmax_h."""
    df = pd.read_csv(io.StringIO(texto), sep=";", skiprows=8, dtype=str)
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    cols = list(df.columns)
    c_data = _coluna(cols, "DATA")
    c_hora = _coluna(cols, "HORA", evitar=("ANT", "TEMPERATURA", "UMIDADE", "PRECIP", "PRESS"))
    alvo = {"temp": _coluna(cols, "TEMPERATURA DO AR", "BULBO SECO"),
            "tmax_h": _coluna(cols, "TEMPERATURA MAXIMA NA HORA ANT"),
            "tmin_h": _coluna(cols, "TEMPERATURA MINIMA NA HORA ANT")}
    hora = (df[c_hora].str.replace(" UTC", "", regex=False).str.replace(":", "", regex=False)
            .str.zfill(4).str[:2])
    data = df[c_data].str.replace("/", "-", regex=False)
    out = pd.DataFrame({"utc": pd.to_datetime(data + " " + hora, format="%Y-%m-%d %H", errors="coerce")})
    for nome, c in alvo.items():
        if c is None:
            out[nome] = np.nan
            continue
        v = pd.to_numeric(df[c].str.replace(",", ".", regex=False), errors="coerce")
        out[nome] = v.where(v > -9990).where(lambda s: s.between(-10, 50))  # -9999 = falta
    return out.dropna(subset=["utc"])


def diario(horario, min_horas=MIN_HORAS):
    """Horário UTC -> diário no dia local (UTC−3)."""
    h = horario.copy()
    h["data"] = (h["utc"] + pd.Timedelta(hours=comum.FUSO_HORAS)).dt.floor("D")
    g = h.groupby("data")
    n = g["temp"].count()
    d = pd.DataFrame({"tmax": g["tmax_h"].max().fillna(g["temp"].max()),
                      "tmin": g["tmin_h"].min().fillna(g["temp"].min()),
                      "horas_validas": n})
    d.loc[n < min_horas, ["tmax", "tmin"]] = np.nan
    return d


def preencher(principal, secundaria):
    """Preenche tmax faltante da principal com a secundária + desvio médio do mês do ano."""
    p, s = principal["tmax"], secundaria["tmax"]
    dif = (p - s).dropna()
    desvio = dif.groupby(dif.index.month).mean()
    fonte = pd.Series(np.where(p.notna(), "principal", "sem_dado"), index=p.index)
    estimado = s + pd.Series(s.index.month, index=s.index).map(desvio)
    usar = p.isna() & estimado.notna()
    out = principal.copy()
    out.loc[usar, "tmax"] = estimado[usar].round(1)
    out.loc[usar, "tmin"] = np.nan
    fonte[usar] = "preenchida"
    out["fonte_tmax"] = fonte
    return out, {int(m): round(float(v), 2) for m, v in desvio.items()}


def ler_bdmep(caminho):
    """Arquivo diário do BDMEP: procura a linha de cabeçalho com a data e a coluna de máxima."""
    with open(caminho, encoding="latin-1") as f:
        linhas = f.read().splitlines()
    i = next(k for k, l in enumerate(linhas) if "DATA" in sem_acento(l) and ";" in l)
    meta = {sem_acento(l.split(":")[0]).strip(): l.split(":", 1)[1].strip()
            for l in linhas[:i] if ":" in l}
    df = pd.read_csv(io.StringIO("\n".join(linhas[i:])), sep=";", dtype=str)
    c_data = _coluna(df.columns, "DATA")
    c_max = _coluna(df.columns, "MAXIMA", evitar=("UMIDADE", "RAJADA", "VENTO", "PRESS"))
    c_min = _coluna(df.columns, "MINIMA", evitar=("UMIDADE", "RAJADA", "VENTO", "PRESS"))
    if c_data is None or c_max is None:
        raise SystemExit("Não achei as colunas de data e de temperatura máxima no arquivo do BDMEP.")
    num = lambda c: pd.to_numeric(df[c].str.replace(",", ".", regex=False), errors="coerce")  # noqa: E731
    d = pd.DataFrame({"tmax": num(c_max), "tmin": num(c_min) if c_min else np.nan})
    d.index = pd.to_datetime(df[c_data], errors="coerce", dayfirst=not re.match(r"\d{4}", str(df[c_data].iloc[0])))
    d = d[d.index.notna()]
    d["tmax"] = d["tmax"].where(d["tmax"].between(-10, 50))
    d["horas_validas"] = np.nan
    codigo = meta.get("CODIGO ESTACAO", meta.get("CODIGO", ""))
    return d.groupby(level=0).first(), {"codigo": codigo, "estacao": meta.get("NOME", ""),
                                        "lat": meta.get("LATITUDE", ""), "lon": meta.get("LONGITUDE", "")}


def inventario(zips):
    linhas = []
    for ano, caminho in zips.items():
        with zipfile.ZipFile(caminho) as z:
            for nome in z.namelist():
                if nome.upper().endswith(".CSV"):
                    meta = ler_cabecalho(z.read(nome)[:2000].decode("latin-1"))
                    meta.update(ano=ano, arquivo=nome)
                    linhas.append(meta)
    inv = pd.DataFrame(linhas).dropna(subset=["lat", "lon"])
    inv["dist_km"] = comum.haversine_km(comum.LAT_BOTUCATU, comum.LON_BOTUCATU, inv["lat"], inv["lon"])
    return inv


def serie_estacao(inv, zips, codigo, datas):
    partes = []
    for _, l in inv[inv["codigo"] == codigo].iterrows():
        with zipfile.ZipFile(zips[l["ano"]]) as z:
            partes.append(ler_horario(z.read(l["arquivo"]).decode("latin-1")))
    d = diario(pd.concat(partes)).reindex(datas)
    d.index.name = "data"
    return d


def gravar(d, info, estacoes, arquivos):
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    d = d.copy()
    d.index.name = "data"
    d["horas_validas"] = d["horas_validas"].astype("Int64")
    col = ["tmax", "tmin", "horas_validas", "fonte_tmax", "estacao"]
    d[col].to_csv(os.path.join(PASTA_SAIDA, "temperatura_diaria.csv"), date_format="%Y-%m-%d",
                  float_format="%.1f", lineterminator="\n")
    if estacoes is not None:
        estacoes.to_csv(os.path.join(PASTA_SAIDA, "estacoes.csv"), float_format="%.4f", lineterminator="\n")
    periodo = d.loc["2015-01-01":"2025-12-31"]
    info.update({
        "gerado_em": dt.date.today().isoformat(),
        "periodo": ["2015-01-01", "2025-12-31"],
        "dias": int(len(periodo)),
        "dias_por_fonte": {k: int(v) for k, v in periodo["fonte_tmax"].value_counts().sort_index().items()},
        "dias_sem_tmax_por_ano": {str(a): int(v) for a, v in
                                  periodo["tmax"].isna().groupby(periodo.index.year).sum().items()},
        "arquivos": arquivos,
        "min_horas_validas": MIN_HORAS,
    })
    with open(os.path.join(PASTA_SAIDA, "clima_versao.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: info[k] for k in ("estacao", "dias_por_fonte", "dias_sem_tmax_por_ano")},
                     ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bdmep", help="arquivo diário exportado do BDMEP (em vez das automáticas)")
    ap.add_argument("--estacao", default=ESTACAO_PADRAO,
                    help=f"código da estação automática principal (padrão {ESTACAO_PADRAO}) ou auto")
    ap.add_argument("--preencher", action="store_true",
                    help="preenche dias sem dado com a segunda estação (padrão: não preenche, só Bauru)")
    ap.add_argument("--sem-preenchimento", action="store_true", help="(padrão; mantido por compatibilidade)")
    a = ap.parse_args()
    datas = pd.date_range(f"{ANOS[0]}-01-01", f"{ANOS[-1]}-12-31", freq="D")

    if a.bdmep:
        d, meta = ler_bdmep(a.bdmep)
        d = d.reindex(datas)
        d["fonte_tmax"] = np.where(d["tmax"].notna(), "principal", "sem_dado")
        d["estacao"] = meta["codigo"]
        info = {"origem": "BDMEP (arquivo diário)", "estacao": meta, "preenchimento": None}
        gravar(d, info, None, {os.path.basename(a.bdmep): sha256(a.bdmep)})
        return

    zips = {ano: baixar(ano) for ano in ANOS}
    inv = inventario(zips)
    est = (inv.groupby("codigo").agg(estacao=("estacao", "first"), uf=("uf", "first"),
                                     lat=("lat", "median"), lon=("lon", "median"), altitude_m=("altitude_m", "median"),
                                     dist_km=("dist_km", "median"), anos=("ano", "nunique"))
           .sort_values("dist_km").head(6))
    series, cob = {}, {}
    for codigo in est.index:
        series[codigo] = serie_estacao(inv, zips, codigo, datas)
        cob[codigo] = float(series[codigo].loc["2015":"2025", "tmax"].notna().mean())
    est["cobertura_tmax_2015_2025"] = pd.Series(cob)
    print("Estações mais próximas de Botucatu:\n", est.round(3).to_string())

    if a.estacao != "auto":
        if a.estacao not in est.index:
            raise SystemExit(f"{a.estacao} não está entre as 6 estações mais próximas: {list(est.index)}")
        principal = a.estacao
    else:
        boas = est[est["cobertura_tmax_2015_2025"] >= COBERTURA_MINIMA]
        principal = (boas if len(boas) else est).index[0]
    secundaria = next((c for c in est.index if c != principal), None)
    d = series[principal].copy()
    desvio = None
    if secundaria and a.preencher and not a.sem_preenchimento:
        d, desvio = preencher(d, series[secundaria])
    else:
        d["fonte_tmax"] = np.where(d["tmax"].notna(), "principal", "sem_dado")
    d["estacao"] = principal
    info = {"origem": "INMET, estações automáticas (dados históricos anuais)",
            "estacao": {"codigo": principal, "nome": est.loc[principal, "estacao"],
                        "lat": round(float(est.loc[principal, "lat"]), 4),
                        "lon": round(float(est.loc[principal, "lon"]), 4),
                        "dist_km": round(float(est.loc[principal, "dist_km"]), 1)},
            "preenchimento": None if desvio is None else {
                "estacao": secundaria, "nome": est.loc[secundaria, "estacao"],
                "dist_km": round(float(est.loc[secundaria, "dist_km"]), 1),
                "desvio_medio_por_mes": desvio}}
    gravar(d, info, est, {f"{ano}.zip": sha256(c) for ano, c in zips.items()})
    # máxima diária de todas as estações próximas, sem preenchimento: permite comparar estações
    # (validacao/comparar_estacoes.py) sem baixar os zips de novo
    todas = pd.DataFrame({c: series[c]["tmax"] for c in est.index})
    todas.index.name = "data"
    todas.to_csv(os.path.join(PASTA_SAIDA, "tmax_estacoes_proximas.csv"), date_format="%Y-%m-%d",
                 float_format="%.1f", lineterminator="\n")


if __name__ == "__main__":
    main()
