"""
Passo 1: série DIÁRIA de internações (SIH/SUS) de residentes em Botucatu/SP, nos três grupos
de doença do PIBIC: respiratórias (J00-J99), cardiovasculares (I00-I99) e diarreicas e
infecciosas intestinais (A00-A09).

Mesma abordagem do extrator do repositório: baixa os arquivos RD de SP direto do FTP do
DATASUS (sem pysus), converte .dbc -> .dbf com pyreaddbc e lê só os registros de
interesse com dbfread. Corrige três problemas do extrator antigo:
  1. Lê as competências até 12 meses depois do fim do período. O RD é organizado por mês
     de PROCESSAMENTO; lendo só os 12 arquivos do ano, as internações do fim de cada ano
     (faturadas em jan-mar do ano seguinte) ficavam de fora.
  2. Tira AIH de continuação de longa permanência (IDENT == "5") e AIHs repetidas
     (mesmo N_AIH em mais de uma competência, fica a primeira).
  3. Preenche com zero os dias sem internação e para com erro se faltar uma competência
     do período (antes o mês era pulado sem aviso).

Recorte:
  - Município de residência (MUNIC_RES) = 350750 (ou a lista passada em --municipios).
  - Diagnóstico principal (DIAG_PRINC): A00-A09, I00-I99, J00-J99.
  - Data: DT_INTER (data de internação), 2015-01-01 a 2025-12-31.
  - Faixas etárias a partir de IDADE + COD_IDADE:
      COD_IDADE 2 = dias, 3 = meses  -> menos de 1 ano
      COD_IDADE 4 = anos
      COD_IDADE 5 = 100 anos + IDADE
    menor5 = 0-4 anos | 5a64 = 5-64 | 65mais = 65+ | idade_ign = sem idade válida.

Uso (da raiz do repositório):
  pip install -r requirements.txt
  python extrator/extrator.py                      # só Botucatu
  python extrator/extrator.py --municipios 350750,350010,... --sufixo _regional

Saídas em dados/corrigida/ (lidas pelos painéis):
  botucatu_{ANO}.csv                mesmo formato da série original
                                    (DATA_EXATA;GRUPO_DOENCA;Total_Internacoes_Dia)
  internacoes_diario.csv            série diária com zeros, só o total de cada grupo
  internacoes_mensal_detalhado.csv  totais por mês, por grupo, faixa etária e subgrupo
  internacoes_resumo_anual.csv      totais anuais e diferença para o relatório final
  internacoes_coleta.json           data da coleta, arquivos usados (competência, tamanho, SHA-256),
                                    arquivos ausentes e cobertura da janela posterior de cada ano
  internacoes_defasagem.csv         internações por grupo, ano e meses entre internação e competência
Em dados_brutos/ (fora do git):
  internacoes_registros.parquet     um registro por internação, para reusar sem baixar de novo
  internacoes_diario_detalhado.csv  série diária por grupo, faixa etária e subgrupo (uso local)
"""
import argparse
import hashlib
import json
import os
from datetime import datetime
from ftplib import FTP, error_perm

import pandas as pd

import comum

FTP_HOST = "ftp.datasus.gov.br"
FTP_DIR = "/dissemin/publicos/SIHSUS/200801_/Dados"
UF = "SP"
MESES_EXTRA = 12

COLUNAS = ["N_AIH", "IDENT", "MUNIC_RES", "IDADE", "COD_IDADE", "DT_INTER", "DIAG_PRINC", "SEXO"]

# prefixo da coluna -> (nome no formato do repositório, intervalo de CID de 3 caracteres)
GRUPOS = {
    "resp": ("Respiratórias (J00-J99)", ("J00", "J99")),
    "cardio": ("Cardiovasculares (I00-I99)", ("I00", "I99")),
    "diarreicas": ("Diarreicas e Infecciosas Intestinais (A00-A09)", ("A00", "A09")),
}

# Totais anuais da Tabela 1 do relatório final (extrator antigo), só para conferência
TOTAIS_RELATORIO = {
    "resp": {2015: 992, 2016: 1146, 2017: 1182, 2018: 1202, 2019: 1197, 2020: 728,
             2021: 911, 2022: 1640, 2023: 1724, 2024: 1579, 2025: 1560},
    "cardio": {2015: 1188, 2016: 1158, 2017: 1120, 2018: 1106, 2019: 1228, 2020: 1128,
               2021: 1070, 2022: 1098, 2023: 1163, 2024: 1284, 2025: 1415},
    "diarreicas": {2015: 49, 2016: 35, 2017: 41, 2018: 16, 2019: 29, 2020: 17,
                   2021: 19, 2022: 21, 2023: 35, 2024: 63, 2025: 38},
}

# Subgrupos (todas as idades), úteis para a modelagem
SUBGRUPOS = {
    "resp_iras_superiores": ("J00", "J06"),          # infecções agudas das vias aéreas superiores
    "resp_influenza_pneumonia": ("J09", "J18"),
    "resp_outras_iras_inferiores": ("J20", "J22"),   # bronquite e bronquiolite agudas
    "resp_cronicas_inferiores": ("J40", "J47"),      # DPOC, asma, bronquiectasia
    "cardio_hipertensivas": ("I10", "I15"),
    "cardio_isquemicas": ("I20", "I25"),
    "cardio_insuf_cardiaca": ("I50", "I50"),
    "cardio_cerebrovasculares": ("I60", "I69"),
}

FAIXAS = ["menor5", "5a64", "65mais", "idade_ign"]


def competencias():
    ano, mes = comum.ANO_INI, 1
    fim = (comum.ANO_FIM + 1) * 12 + MESES_EXTRA  # índice mês absoluto
    while ano * 12 + mes <= fim:
        yield ano, mes
        mes += 1
        if mes > 12:
            ano, mes = ano + 1, 1


def nome_arquivo(ano, mes):
    return f"RD{UF}{ano % 100:02d}{mes:02d}.dbc"


def baixar_todos():
    """Baixa o que falta. Grava em .part e só renomeia no fim, para que um download
    interrompido não seja tomado como arquivo completo na próxima execução.
    Devolve (caminhos, faltando, datas_ftp), em que datas_ftp tem a data de modificação que o
    FTP informa para cada arquivo baixado nesta execução (comando MDTM), quando ele responde."""
    pasta = os.path.join(comum.PASTA_BRUTOS, "sih_rd")
    os.makedirs(pasta, exist_ok=True)
    caminhos, faltando, datas_ftp = [], [], {}
    ftp = None
    for ano, mes in competencias():
        nome = nome_arquivo(ano, mes)
        destino = os.path.join(pasta, nome)
        if os.path.exists(destino) and os.path.getsize(destino) > 0:
            caminhos.append(destino)
            continue
        if ftp is None:
            ftp = FTP(FTP_HOST, timeout=120)
            ftp.login()
            ftp.cwd(FTP_DIR)
        parcial = destino + ".part"
        try:
            print(f"Baixando {nome}")
            with open(parcial, "wb") as f:
                ftp.retrbinary(f"RETR {nome}", f.write)
            os.replace(parcial, destino)
            caminhos.append(destino)
            try:
                datas_ftp[nome] = ftp.sendcmd(f"MDTM {nome}").split()[-1]
            except Exception:
                pass
        except error_perm:
            if os.path.exists(parcial):
                os.remove(parcial)
            faltando.append((ano, mes))
    if ftp is not None:
        ftp.quit()
    return caminhos, faltando, datas_ftp


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def competencia_do_arquivo(nome):
    """'RDSP2510.dbc' -> (2025, 10)."""
    base = os.path.basename(nome)
    return 2000 + int(base[4:6]), int(base[6:8])


def cobertura_da_janela(nomes_disponiveis, meses_extra=MESES_EXTRA):
    """Para cada ano do período, quantas competências da janela posterior (os `meses_extra`
    meses seguintes ao fim do ano) estavam disponíveis. Os registros de um ano continuam
    chegando nos arquivos seguintes; uma janela menor que a planejada deixa o ano sujeito a
    revisão. Não é medida de completude: só diz quais arquivos foram lidos."""
    disp = {competencia_do_arquivo(n) for n in nomes_disponiveis}
    out = {}
    for ano in range(comum.ANO_INI, comum.ANO_FIM + 1):
        janela = [(ano + 1 + (m - 1) // 12, (m - 1) % 12 + 1) for m in range(1, meses_extra + 1)]
        presentes = [c for c in janela if c in disp]
        out[str(ano)] = {"meses_previstos": meses_extra, "meses_lidos": len(presentes),
                         "ultima_competencia_lida": (f"{max(presentes)[0]}-{max(presentes)[1]:02d}"
                                                     if presentes else None),
                         "completa": len(presentes) == meses_extra}
    return out


def conferir_janela(cobertura, aceitar):
    """A janela posterior planejada (MESES_EXTRA) é critério do método. Se algum ano ficou com
    menos meses lidos, para com erro, a menos que --aceitar-janela-incompleta seja usado; nesse
    caso o estado incompleto fica registrado em internacoes_coleta.json."""
    curtos = {a: c["meses_lidos"] for a, c in cobertura.items() if not c["completa"]}
    if not curtos:
        return
    texto = ", ".join(f"{a}: {n} de {MESES_EXTRA} meses" for a, n in curtos.items())
    if not aceitar:
        raise SystemExit(
            f"Janela posterior incompleta ({texto}). Os totais desses anos podem subir quando os "
            "arquivos seguintes forem publicados. Rode de novo mais tarde ou use "
            "--aceitar-janela-incompleta (o estado fica registrado em internacoes_coleta.json).")
    print(f"ATENÇÃO: seguindo com janela posterior incompleta ({texto}); registrado na coleta.")


def defasagem(df):
    """Internações por grupo, ano de internação e defasagem em meses entre o mês de internação
    e a competência (arquivo) em que a AIH apareceu pela primeira vez. Serve para medir quanto
    de cada ano chega depois de 1, 2, ... meses e validar a janela posterior."""
    comp = df["arquivo"].map(competencia_do_arquivo)
    meses_comp = comp.map(lambda c: c[0] * 12 + c[1])
    meses_int = df["data"].dt.year * 12 + df["data"].dt.month
    tab = pd.DataFrame({"grupo": df["grupo"], "ano_internacao": df["data"].dt.year,
                        "meses_defasagem": (meses_comp - meses_int).astype(int)})
    return (tab.groupby(["grupo", "ano_internacao", "meses_defasagem"]).size()
            .rename("internacoes").reset_index())


def conferir_faltando(faltando, permitir):
    """Competência ausente dentro do período = série com buraco. Para com erro, a menos
    que --permitir-faltando seja usado. Ausentes depois do período são normais."""
    if not faltando:
        return
    nomes = ", ".join(nome_arquivo(a, m) for a, m in faltando)
    no_periodo = [(a, m) for a, m in faltando if a <= comum.ANO_FIM]
    if no_periodo and not permitir:
        raise SystemExit(
            f"Faltam arquivos do período {comum.ANO_INI}-{comum.ANO_FIM}: "
            f"{', '.join(nome_arquivo(a, m) for a, m in no_periodo)}.\n"
            "Baixe à mão em https://datasus.saude.gov.br/transferencia-de-arquivos/ e ponha em "
            "dados_brutos/sih_rd/, ou rode com --permitir-faltando (a série fica incompleta).")
    if no_periodo:
        print(f"ATENÇÃO: seguindo sem arquivos do período (série incompleta): {nomes}")
    else:
        print(f"Não estão no FTP (normal para os meses mais recentes): {nomes}")


def grupo_do_cid(cid):
    """Devolve o prefixo do grupo (resp/cardio/diarreicas) ou None."""
    c = str(cid).strip().upper()[:3]
    for g, (_, (ini, fim)) in GRUPOS.items():
        if ini <= c <= fim and len(c) == 3:
            return g
    return None


def ler_registros(caminho_dbc, municipios, apagar_dbf=True):
    """Lê do .dbc só os residentes dos municípios pedidos com diagnóstico dos três grupos."""
    from dbfread import DBF
    import pyreaddbc

    caminho_dbf = caminho_dbc[:-4] + ".dbf"
    if not os.path.exists(caminho_dbf):
        pyreaddbc.dbc2dbf(caminho_dbc, caminho_dbf)
    linhas = []
    for reg in DBF(caminho_dbf, encoding="latin-1", load=False):
        if str(reg.get("MUNIC_RES", "")).strip() not in municipios:
            continue
        if grupo_do_cid(reg.get("DIAG_PRINC", "")) is None:
            continue
        linha = {c: reg.get(c) for c in COLUNAS}
        linha["arquivo"] = os.path.basename(caminho_dbc)
        linhas.append(linha)
    if apagar_dbf:
        os.remove(caminho_dbf)  # o .dbf de SP é grande; o .dbc fica guardado
    return pd.DataFrame(linhas, columns=COLUNAS + ["arquivo"])


def idade_em_anos(idade, cod_idade):
    """Converte IDADE/COD_IDADE do SIH para anos (float); NaN quando inválida."""
    idade = pd.to_numeric(idade, errors="coerce")
    cod = cod_idade.astype(str).str.strip()
    anos = pd.Series(float("nan"), index=idade.index)
    anos[cod.isin(["2", "3"])] = 0.0
    anos[cod == "4"] = idade[cod == "4"]
    anos[cod == "5"] = 100 + idade[cod == "5"]
    anos[(anos < 0) | (anos > 120)] = float("nan")
    return anos


def faixa_etaria(anos):
    faixa = pd.Series("idade_ign", index=anos.index)
    faixa[anos < 5] = "menor5"
    faixa[(anos >= 5) & (anos < 65)] = "5a64"
    faixa[anos >= 65] = "65mais"
    return faixa


def limpar(df):
    """Aplica os recortes e devolve (registros, log de quantos saíram em cada etapa)."""
    for c in COLUNAS:
        df[c] = df[c].fillna("").astype(str).str.strip().str.upper()
    df = df.copy()
    df["grupo"] = df["DIAG_PRINC"].map(grupo_do_cid)
    df = df[df["grupo"].notna()]
    log = {"lidos_3_grupos": len(df)}

    df = df[df["IDENT"] != "5"]
    log["sem_longa_permanencia"] = len(df)

    df = df.sort_values("arquivo", kind="stable")
    com_aih = df["N_AIH"] != ""
    df = pd.concat([df[com_aih].drop_duplicates("N_AIH", keep="first"), df[~com_aih]])
    log["sem_aih_repetida"] = len(df)

    df["data"] = pd.to_datetime(df["DT_INTER"], format="%Y%m%d", errors="coerce")
    log["data_invalida"] = int(df["data"].isna().sum())
    df = df[df["data"].between(comum.DATA_INI, comum.DATA_FIM)].copy()
    log["dentro_do_periodo"] = len(df)

    df["idade_anos"] = idade_em_anos(df["IDADE"], df["COD_IDADE"])
    df["faixa"] = faixa_etaria(df["idade_anos"])
    df["cid3"] = df["DIAG_PRINC"].str[:3]
    return df, log


def serie_diaria(df):
    datas = pd.date_range(comum.DATA_INI, comum.DATA_FIM, freq="D")
    diario = pd.DataFrame(index=datas)
    for g in GRUPOS:
        sub = df[df["grupo"] == g]
        diario[f"{g}_total"] = sub.groupby("data").size()
        por_faixa = sub.groupby(["data", "faixa"]).size().unstack(fill_value=0)
        for faixa in FAIXAS:
            diario[f"{g}_{faixa}"] = por_faixa[faixa] if faixa in por_faixa else 0
    for nome, (ini, fim) in SUBGRUPOS.items():
        mask = df["cid3"].between(ini, fim)
        diario[nome] = df[mask].groupby("data").size()
    diario = diario.fillna(0).astype(int)
    diario.index.name = "data"
    return diario


def resumo(diario, df):
    anos = diario.index.year
    anual = pd.DataFrame(index=sorted(set(anos)))
    anual.index.name = "ano"
    for g in GRUPOS:
        col = f"{g}_total"
        anual[col] = diario[col].groupby(anos).sum()
        anual[f"{g}_relatorio"] = pd.Series(TOTAIS_RELATORIO[g])
        anual[f"{g}_dif_vs_relatorio"] = anual[col] - anual[f"{g}_relatorio"]
        anual[f"{g}_dezembro"] = diario.loc[diario.index.month == 12, col].groupby(
            diario.index[diario.index.month == 12].year).sum()
        # conferência interna: faixas somam o total do grupo
        faixas = diario[[f"{g}_{f}" for f in FAIXAS]].sum(axis=1)
        assert (faixas == diario[col]).all(), g
    assert sum(diario[f"{g}_total"].sum() for g in GRUPOS) == len(df)
    return anual


def gravar_series(diario, saida, sfx=""):
    """Série diária pública só com o total de cada grupo; faixa etária e subgrupo só por mês.

    Contagens diárias por faixa etária ou subgrupo têm muitas células de 1 ou 2 internações,
    o que facilita reconhecer pacientes numa cidade pequena. A versão diária completa fica em
    dados_brutos/ (fora do git), para uso local."""
    diario[[f"{g}_total" for g in GRUPOS]].to_csv(
        os.path.join(saida, f"internacoes_diario{sfx}.csv"), date_format="%Y-%m-%d")
    mensal = diario.groupby(diario.index.to_period("M")).sum()
    mensal.index = mensal.index.astype(str)
    mensal.index.name = "mes"
    mensal.to_csv(os.path.join(saida, f"internacoes_mensal_detalhado{sfx}.csv"))
    os.makedirs(comum.PASTA_BRUTOS, exist_ok=True)
    diario.to_csv(os.path.join(comum.PASTA_BRUTOS, f"internacoes_diario_detalhado{sfx}.csv"))


def formato_repositorio(diario, pasta):
    """Grava os CSVs anuais no formato do GitHub (só dias com internação, como antes)."""
    os.makedirs(pasta, exist_ok=True)
    longo = (diario[[f"{g}_total" for g in GRUPOS]]
             .rename(columns={f"{g}_total": nome for g, (nome, _) in GRUPOS.items()})
             .rename_axis("DATA_EXATA").reset_index()
             .melt(id_vars="DATA_EXATA", var_name="GRUPO_DOENCA", value_name="Total_Internacoes_Dia"))
    longo = longo[longo["Total_Internacoes_Dia"] > 0].sort_values(["DATA_EXATA", "GRUPO_DOENCA"])
    for ano, parte in longo.groupby(longo["DATA_EXATA"].dt.year):
        parte = parte.assign(DATA_EXATA=parte["DATA_EXATA"].dt.strftime("%Y-%m-%d"))
        parte.to_csv(os.path.join(pasta, f"botucatu_{ano}.csv"), sep=";", index=False,
                     encoding="utf-8-sig")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--municipios", default=comum.MUNICIPIO_BOTUCATU,
                    help="códigos IBGE de 6 dígitos separados por vírgula")
    ap.add_argument("--sufixo", default="", help="ex.: _regional, para não sobrescrever a série de Botucatu")
    ap.add_argument("--permitir-faltando", action="store_true",
                    help="segue mesmo se faltar um arquivo do período (a série fica incompleta)")
    ap.add_argument("--aceitar-janela-incompleta", action="store_true",
                    help="segue mesmo se a janela posterior de algum ano tiver menos de "
                         f"{MESES_EXTRA} meses (os totais desse ano ficam sujeitos a revisão)")
    args = ap.parse_args()
    municipios = {m.strip() for m in args.municipios.split(",") if m.strip()}

    comum.garantir_pastas()
    caminhos, faltando, datas_ftp = baixar_todos()
    conferir_faltando(faltando, args.permitir_faltando)
    cobertura = cobertura_da_janela([os.path.basename(c) for c in caminhos])
    conferir_janela(cobertura, args.aceitar_janela_incompleta)
    partes = []
    for caminho in caminhos:
        print(f"Lendo {os.path.basename(caminho)}")
        partes.append(ler_registros(caminho, municipios))
    df, log = limpar(pd.concat(partes, ignore_index=True))
    diario = serie_diaria(df)
    anual = resumo(diario, df)

    sfx = args.sufixo
    saida = comum.PASTA_SAIDA
    defasagem(df).to_csv(os.path.join(saida, f"internacoes_defasagem{sfx}.csv"), index=False)
    df.to_parquet(os.path.join(comum.PASTA_BRUTOS, f"internacoes_registros{sfx}.parquet"), index=False)
    gravar_series(diario, saida, sfx)
    anual.to_csv(os.path.join(saida, f"internacoes_resumo_anual{sfx}.csv"))
    formato_repositorio(diario, saida if not sfx else os.path.join(saida, f"formato{sfx}"))
    if len(municipios) > 1:
        por_mun = df.groupby([df["data"].dt.year.rename("ano"), "grupo", "MUNIC_RES"]).size().unstack(fill_value=0)
        por_mun.to_csv(os.path.join(saida, f"internacoes_por_municipio{sfx}.csv"))

    coleta = {
        "data_da_coleta": datetime.now().isoformat(timespec="seconds"),
        "fonte": f"ftp://{FTP_HOST}{FTP_DIR}",
        "municipios": sorted(municipios),
        "periodo": [comum.DATA_INI, comum.DATA_FIM],
        "meses_extra_planejados": MESES_EXTRA,
        "arquivos": {os.path.basename(c): os.path.getsize(c) for c in caminhos},
        "arquivos_detalhe": [
            {"arquivo": os.path.basename(c),
             "competencia": "{}-{:02d}".format(*competencia_do_arquivo(c)),
             "bytes": os.path.getsize(c), "sha256": sha256(c),
             "data_no_ftp": datas_ftp.get(os.path.basename(c)),
             "data_local": datetime.fromtimestamp(os.path.getmtime(c)).isoformat(timespec="seconds")}
            for c in caminhos],
        "faltando": [nome_arquivo(a, m) for a, m in faltando],
        "cobertura_da_janela": cobertura,
        "janela_incompleta_aceita": bool(args.aceitar_janela_incompleta
                                         and any(not c["completa"] for c in cobertura.values())),
        "registros_por_etapa": log,
    }
    with open(os.path.join(saida, f"internacoes_coleta{sfx}.json"), "w", encoding="utf-8") as f:
        json.dump(coleta, f, ensure_ascii=False, indent=2)

    print("\nRegistros em cada etapa:", log)
    print("\nResumo anual:\n", anual.to_string())
    n = len(diario)
    for g in GRUPOS:
        for faixa in ["total", "menor5", "65mais"]:
            col = f"{g}_{faixa}"
            z = int((diario[col] == 0).sum())
            print(f"{col}: média {diario[col].mean():.2f}/dia, {z} dias com zero ({100*z/n:.1f}%)")
    print(f"Sem idade válida: {int(sum(diario[f'{g}_idade_ign'].sum() for g in GRUPOS))} internações")


if __name__ == "__main__":
    main()
