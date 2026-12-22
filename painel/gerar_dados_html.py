"""Gera docs/dados.json e as exportações em CSV (docs/exportacoes/) para o painel em HTML.

Todas as contas ficam no Python (analise.py), para os números baterem com o artigo; a página
só desenha e soma. Rode da raiz do repositório:
    python painel/gerar_dados_html.py

Lê as duas séries (dados/original e dados/corrigida). O painel e as exportações mostram só a
corrigida; a original entra apenas na comparação entre os extratores (`comparacao` e
comparacao_extratores.csv). A saída é determinística: rodar duas vezes com os mesmos dados
gera arquivos idênticos (não há data de geração; a versão vem de dados/corrigida/coleta_versao.json).

Análise principal (desde a versão 3 do esquema, decisão da orientação registrada em
documentacao/DECISOES_PENDENTES.md): Mann-Kendall anual com Theil-Sen e IC de Sen; Mann-Kendall
sazonal com dependência entre meses (Hirsch e Slack, 1984) com Theil-Sen sazonal. Complementar: Holm nos 6 testes
(3 anuais e 3 sazonais com dependência) da série completa. O Mann-Kendall sazonal supondo meses
independentes (Hirsch et al., 1982), usado no relatório final, continua no JSON e é mostrado ao lado.

Esquema do JSON (versão 5: só a série corrigida; sazonalidade por estações do ano; ondas de calor):
  versao_esquema, versao_dados, data_coleta, ultima_competencia, cobertura_janela, fonte,
  inicio, fim, anos, meses, serie_principal, grupos, cenarios,
  estacoes                                           nomes e datas das 4 estações
  series.corrigida.diario.<grupo>                    contagem por dia (com zeros), desde `inicio`
  series.<serie>.mensal.<grupo>                      total por mês (meses em `meses`)
  series.<serie>.estatisticas.<cenario>.<grupo>      análises principais e complementares
  series.<serie>.elevados.<grupo>                    dias com contagem elevada (Poisson)
  series.<serie>.diagnostico_elevados.<grupo>        sinalizações esperadas ao acaso, dispersão
  series.<serie>.holm                                p ajustado por Holm: <g>_anual e <g>_sazonal
                                                     (sazonal = com dependência), série completa
  mk_anual_corrigido                                 p do MK anual com correções para
                                                     autocorrelação (sensibilidade; de validacao/)
  comparacao                                         original x corrigida
  calor                                              ondas de calor (INMET) e modelo com
                                                     defasagem (desde a versão 5; ver ondas_calor.py).
                                                     {"disponivel": false} sem dados/clima/
"""
import argparse
import csv
import json
import math
import os
import sys

GRUPOS = ["resp", "cardio", "diarreicas"]
NOMES = {"resp": "Respiratórias (J00–J99)", "cardio": "Cardiovasculares (I00–I99)",
         "diarreicas": "Diarreicas e infecciosas intestinais (A00–A09)"}
CENARIOS = {
    "completa": {"nome": "Série completa", "excluir": [], "tipo": "principal"},
    "sem_2020_2021": {"nome": "Sem 2020–2021", "excluir": [2020, 2021], "tipo": "sensibilidade"},
    "sem_2025": {"nome": "Sem 2025", "excluir": [2025], "tipo": "sensibilidade"},
}
ALFA_ELEVADO = 0.01


def r(x, n=3):
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) else round(x, n)


def rp(p):
    """Valor-p com 4 algarismos significativos (não arredonda p muito pequeno para zero)."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return None
    return float(f"{float(p):.4g}")


def estatisticas(an, sub):
    anual = an.totais_anuais(sub)
    mens = an.totais_mensais(sub)
    estacoes = an.perfil_estacoes(sub)
    out = {}
    for g in GRUPOS:
        x = anual[g].values
        mk = an.mann_kendall(x, anual.index.values)
        ic = an.theil_sen_ic(x, anual.index.values)
        saz = an.mann_kendall_sazonal(mens[g])
        dep = an.mann_kendall_sazonal_dependencia(mens[g])
        ic_saz = an.theil_sen_sazonal_ic(mens[g])
        ic_saz_dep = an.theil_sen_sazonal_ic(mens[g], dependencia=True)
        ac = an.autocorrelacao(x, (1,))
        ac_m = an.autocorrelacao(an.residuos_sazonais(mens[g]).values, (1, 2, 3, 12))
        out[g] = {
            "anos": [int(a) for a in anual.index],
            "totais": [int(v) for v in x],
            # análise principal: mk (anual), mk_sazonal_dependencia (sazonal) e theil_sen_ic.
            # mk_sazonal (meses independentes) é a do relatório final, mostrada ao lado
            "mk": {"n": mk["n"], "S": r(mk["S"], 0), "tau": r(mk["tau"]), "z": r(mk["Z"]),
                   "p": rp(mk["p"]), "theil_sen": r(mk["theil_sen"], 2),
                   "intercepto": r(mk["intercepto"], 2)},
            "mk_sazonal": {"S": r(saz["S"], 0), "z": r(saz["Z"]), "p": rp(saz["p"]),
                           "theil_sen": r(saz["theil_sen"], 2)},
            "theil_sen_ic": {"inf": r(ic["ic_inf"], 2), "sup": r(ic["ic_sup"], 2), "nivel": 0.95},
            "mk_sazonal_dependencia": {"z": r(dep["Z"]), "p": rp(dep["p"]),
                                       "var_S": r(dep["var_S"], 1),
                                       "var_S_independente": r(dep["var_S_independente"], 1)},
            "theil_sen_sazonal_ic": {"inf": r(ic_saz["ic_inf"], 2), "sup": r(ic_saz["ic_sup"], 2)},
            "theil_sen_sazonal_ic_dependencia": {"inf": r(ic_saz_dep["ic_inf"], 2),
                                                 "sup": r(ic_saz_dep["ic_sup"], 2)},
            "autocorrelacao_anual": {"lag1": r(ac[1]), "limite_95": r(ac["limite_95"]),
                                     "pearson_anos_seguidos": r(an.correlacao_anos_seguidos(x))},
            "autocorrelacao_mensal": {"lag1": r(ac_m[1]), "lag2": r(ac_m[2]), "lag3": r(ac_m[3]),
                                      "lag12": r(ac_m[12]), "limite_95": r(ac_m["limite_95"]),
                                      "n": ac_m["n"]},
            # sazonalidade descritiva por estação do ano (com zeros; e só dias com internação)
            "estacoes": {k: ([r(v) for v in estacoes[g][k]] if k in ("media", "min", "max", "sem_zeros")
                             else estacoes[g][k]) for k in ("media", "min", "max", "ano_min", "ano_max",
                                                             "sem_zeros")},
        }
    return out


def gerar(an, raiz):
    pasta = {s: os.path.join(raiz, "dados", s) for s in ("original", "corrigida")}
    series = {s: an.carregar_serie(p) for s, p in pasta.items()}
    if series["corrigida"].empty:
        raise SystemExit("Faltam os CSVs de dados/corrigida/ (rode extrator/extrator.py).")
    with open(os.path.join(pasta["corrigida"], "coleta_versao.json"), encoding="utf-8") as f:
        versao = json.load(f)
    d = series["corrigida"]
    anos = sorted(d.index.year.unique().tolist())
    saida = {
        "versao_esquema": 5,
        "estacoes": {"nomes": an.ESTACOES,
                     "inicio": ["21/12", "20/03", "21/06", "22/09"],
                     "fim": ["19/03", "20/06", "21/09", "20/12"],
                     "regra": "ano civil: o verão de um ano reúne 01/01 a 19/03 e 21/12 a 31/12"},
        "analise_principal": {"anual": "mk", "sazonal": "mk_sazonal_dependencia",
                              "relatorio_final_sazonal": "mk_sazonal",
                              "holm": "complementar; 6 testes da série completa: 3 anuais e 3 sazonais com dependência"},
        "versao_dados": versao["versao"],
        "data_coleta": versao["data_da_coleta"][:10],
        "ultima_competencia": versao["ultima_competencia"],
        "arquivos_rd": versao["quantidade_de_arquivos_rd"],
        "arquivos_ausentes": versao["arquivos_ausentes"],
        "meses_extra_planejados": versao["meses_extra_planejados"],
        "cobertura_janela": {a: c["meses_lidos"] for a, c in versao["cobertura_da_janela"].items()},
        "fonte": "SIH/SUS (DATASUS), arquivos RD de SP; residentes de Botucatu/SP (MUNIC_RES 350750)",
        "inicio": d.index[0].strftime("%Y-%m-%d"),
        "fim": d.index[-1].strftime("%Y-%m-%d"),
        "anos": anos,
        "meses": [f"{y}-{m:02d}" for y, m in an.totais_mensais(d).index],
        "serie_principal": "corrigida",
        "grupos": {g: NOMES[g] for g in GRUPOS},
        "cenarios": CENARIOS,
        "alfa_elevado": ALFA_ELEVADO,
        "series": {},
    }
    for s, ds in series.items():
        if s != "corrigida":
            continue  # a série original só entra na comparação entre extratores
        ds = ds.reindex(d.index).fillna(0).astype(int)
        mensal = an.totais_mensais(ds)
        est = {c: estatisticas(an, ds[~ds.index.year.isin(cfg["excluir"])])
               for c, cfg in CENARIOS.items()}
        familia = {}
        for g in GRUPOS:
            familia[f"{g}_anual"] = est["completa"][g]["mk"]["p"]
            familia[f"{g}_sazonal"] = est["completa"][g]["mk_sazonal_dependencia"]["p"]
        holm = {k: rp(v) for k, v in an.holm(familia).items()}
        elevados, diag = {}, {}
        for g in GRUPOS:
            at = an.dias_atipicos(ds[g], ALFA_ELEVADO)
            sel = at[at["atipico"]]
            elevados[g] = [[i.strftime("%Y-%m-%d"), int(v), r(l, 2), int(k),
                            rp(an.p_cauda_poisson(int(v), float(l)))]
                           for i, v, l, k in zip(sel.index, sel["valor"], sel["lam"], sel["limiar"])]
            diag[g] = {"observados": len(elevados[g]),
                       "esperados_ao_acaso": r(an.sinalizacoes_esperadas_ao_acaso(ds[g], ALFA_ELEVADO), 1),
                       "dias_testados": int((at["lam"] > 0).sum()),
                       "razao_var_media": r(an.dispersao_mensal(ds[g]), 2)}
        saida["series"][s] = {
            "diario": {g: ds[g].tolist() for g in GRUPOS},
            "mensal": {g: mensal[g].astype(int).tolist() for g in GRUPOS},
            "estatisticas": est,
            "holm": holm,
            "elevados": elevados,
            "diagnostico_elevados": diag,
        }

    arq = os.path.join(raiz, "validacao", "mk_anual_corrigido.json")
    if os.path.exists(arq):
        with open(arq, encoding="utf-8") as f:
            saida["mk_anual_corrigido"] = json.load(f)
    comp = an.comparar_series(series["original"], d)
    po = an.perfil_sazonal(series["original"].reindex(d.index).fillna(0))
    pc = an.perfil_sazonal(d)
    saida["comparacao"] = {
        "total": {g: {k: (r(v, 2) if isinstance(v, float) else v) for k, v in comp["total"][g].items()}
                  for g in GRUPOS},
        "por_ano": {g: {"original": comp["por_ano"][g]["original"].astype(int).tolist(),
                        "corrigida": comp["por_ano"][g]["corrigida"].astype(int).tolist()}
                    for g in GRUPOS},
        "recuperadas_por_mes_do_ano": {g: comp["por_mes_do_ano"][g].astype(int).tolist() for g in GRUPOS},
        "sazonal_original": {g: [r(v) for v in po[(g, "media")]] for g in GRUPOS},
        "sazonal_corrigida": {g: [r(v) for v in pc[(g, "media")]] for g in GRUPOS},
    }
    import ondas_calor as oc
    saida["calor"], analise_calor = oc.bloco_json(raiz, d)
    saida["_analise_calor"] = analise_calor
    return saida, series


def escrever_csv(caminho, cabecalho, linhas):
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cabecalho)
        w.writerows(linhas)


def exportar(saida, series, an, pasta):
    """CSVs agregados (separador vírgula, decimal ponto, UTF-8). Metadados em metadados.json."""
    os.makedirs(pasta, exist_ok=True)
    serie_nomes = ["corrigida"]
    d0 = series["corrigida"].index
    cab = ["respiratorias", "cardiovasculares", "diarreicas"]
    linhas = []
    for s in serie_nomes:
        dg = saida["series"][s]["diario"]
        for i, dia in enumerate(d0):
            linhas.append([dia.strftime("%Y-%m-%d")] + [dg[g][i] for g in GRUPOS])
    escrever_csv(os.path.join(pasta, "internacoes_diarias.csv"), ["data"] + cab, linhas)
    linhas = []
    for s in serie_nomes:
        m = saida["series"][s]["mensal"]
        for k, mes in enumerate(saida["meses"]):
            linhas.append([mes] + [m[g][k] for g in GRUPOS])
    escrever_csv(os.path.join(pasta, "internacoes_mensais.csv"), ["mes"] + cab, linhas)
    linhas = []
    for s in serie_nomes:
        e = saida["series"][s]["estatisticas"]["completa"]
        for k, a in enumerate(saida["anos"]):
            linhas.append([a] + [e[g]["totais"][k] for g in GRUPOS])
    escrever_csv(os.path.join(pasta, "internacoes_anuais.csv"), ["ano"] + cab, linhas)
    linhas = []
    for s in serie_nomes:
        for c in CENARIOS:
            for g in GRUPOS:
                z = saida["series"][s]["estatisticas"][c][g]["estacoes"]
                for k, nome in enumerate(an.ESTACOES):
                    linhas.append([c, g, nome, z["media"][k], z["min"][k], z["ano_min"][k],
                                   z["max"][k], z["ano_max"][k], z["sem_zeros"][k]])
    escrever_csv(os.path.join(pasta, "sazonalidade.csv"),
                 ["cenario", "grupo", "estacao", "media_internacoes_dia", "min_media_anual",
                  "ano_min", "max_media_anual", "ano_max", "media_so_dias_com_internacao"], linhas)
    linhas = []
    for s in serie_nomes:
        holm = saida["series"][s]["holm"]
        for c, cfg in CENARIOS.items():
            for g in GRUPOS:
                e = saida["series"][s]["estatisticas"][c][g]
                periodo = f"{e['anos'][0]}-{e['anos'][-1]}" + (
                    " sem " + ",".join(map(str, cfg["excluir"])) if cfg["excluir"] and
                    cfg["excluir"][-1] < e["anos"][-1] else "")
                h_a = holm[f"{g}_anual"] if c == "completa" else None
                h_s = holm[f"{g}_sazonal"] if c == "completa" else None
                linhas += [
                    [c, periodo, g, "Mann-Kendall anual", "principal", e["mk"]["n"], e["mk"]["S"],
                     e["mk"]["tau"], e["mk"]["z"], e["mk"]["p"], h_a, e["mk"]["theil_sen"],
                     e["theil_sen_ic"]["inf"], e["theil_sen_ic"]["sup"], "internações/ano"],
                    [c, periodo, g, "Mann-Kendall sazonal com dependência (Hirsch e Slack, 1984)",
                     "principal", len(e["anos"]) * 12, e["mk_sazonal"]["S"], None,
                     e["mk_sazonal_dependencia"]["z"], e["mk_sazonal_dependencia"]["p"], h_s,
                     e["mk_sazonal"]["theil_sen"], e["theil_sen_sazonal_ic_dependencia"]["inf"],
                     e["theil_sen_sazonal_ic_dependencia"]["sup"], "internações/mês, por ano"],
                    [c, periodo, g, "Mann-Kendall sazonal supondo meses independentes (Hirsch et al., 1982)",
                     "relatório final", len(e["anos"]) * 12, e["mk_sazonal"]["S"], None,
                     e["mk_sazonal"]["z"], e["mk_sazonal"]["p"], None, e["mk_sazonal"]["theil_sen"],
                     e["theil_sen_sazonal_ic"]["inf"], e["theil_sen_sazonal_ic"]["sup"],
                     "internações/mês, por ano"],
                ]
    escrever_csv(os.path.join(pasta, "estatisticas.csv"),
                 ["cenario", "periodo", "grupo", "teste", "tipo", "n", "S", "tau", "z", "p",
                  "p_holm", "theil_sen", "ic95_inf", "ic95_sup", "unidade_inclinacao"],
                 linhas)
    linhas = []
    co = an.comparar_series(series["original"], series["corrigida"])
    for g in GRUPOS:
        for (a, m), row in co["por_mes"][g].iterrows():
            linhas.append([g, int(a), int(m), int(row["original"]), int(row["corrigida"]),
                           int(row["corrigida"] - row["original"])])
    escrever_csv(os.path.join(pasta, "comparacao_extratores.csv"),
                 ["grupo", "ano", "mes", "original", "corrigida", "diferenca"], linhas)
    calor = saida["calor"]
    if calor["disponivel"]:
        import ondas_calor as oc
        diaria, eps, lags = oc.linhas_exportacao(calor, saida["_analise_calor"], series["corrigida"].index)
        escrever_csv(os.path.join(pasta, "temperatura_ondas_calor_diaria.csv"),
                     ["data", "tmax", "tmax_media_mes", "limiar", "diferenca_da_media", "dia_quente",
                      "em_onda", "fonte_tmax"], diaria)
        escrever_csv(os.path.join(pasta, "ondas_calor_episodios.csv"),
                     ["inicio", "fim", "dias", "nivel", "tmax_max", "excesso_max", "excesso_medio",
                      "resp_observado", "resp_esperado", "cardio_observado", "cardio_esperado",
                      "cardiorresp_observado", "cardiorresp_esperado"], eps)
        escrever_csv(os.path.join(pasta, "ondas_calor_defasagem.csv"),
                     ["exposicao", "desfecho", "defasagem", "rr", "ic95_inf", "ic95_sup", "p",
                      "dias_expostos"], lags)
    meta = {
        "versao_dados": saida["versao_dados"], "data_coleta": saida["data_coleta"],
        "ultima_competencia": saida["ultima_competencia"], "fonte": saida["fonte"],
        "periodo": [saida["inicio"], saida["fim"]],
        "unidade": "internações (AIH) de residentes de Botucatu/SP, pela data de internação",
        "grupos": saida["grupos"],
        "formato": "CSV, separador vírgula, decimal ponto, UTF-8",
        "serie": "dados do extrator corrigido (lê 12 meses de arquivos depois de cada ano); a versão "
                 "do relatório final só aparece em comparacao_extratores.csv",
        "estacoes": saida["estacoes"],
        "cenarios": CENARIOS,
        "arquivos": {
            "internacoes_diarias.csv": "contagem por dia, com zeros",
            "internacoes_mensais.csv": "total por mês",
            "internacoes_anuais.csv": "total por ano",
            "sazonalidade.csv": "média de internações por dia em cada estação do ano (com zeros), "
                                "mínimo e máximo das médias anuais e seus anos; e a média só dos "
                                "dias com internação, como no relatório final",
            "estatisticas.csv": "Mann-Kendall, Theil-Sen e intervalos; tipo = principal (anual e "
                                "sazonal com dependência) ou relatório final (sazonal supondo "
                                "meses independentes); p_holm (complementar) só na série completa, nos "
                                "6 testes",
            "comparacao_extratores.csv": "total por mês no extrator original (relatório final) e no "
                                         "corrigido, e a diferença",
        },
    }
    if calor["disponivel"]:
        meta["clima"] = {"origem": calor["origem"], "estacao": calor["estacao"],
                         "referencia_tmax_media_mes": calor["referencia"]["modo"]}
        meta["arquivos"].update({
            "temperatura_ondas_calor_diaria.csv": "temperatura máxima diária (INMET), média do mês, "
                                                  "limiar (+5 °C), dia quente, dia em onda e origem do dado",
            "ondas_calor_episodios.csv": "sequências de 2 dias quentes ou mais, nível pela duração; nas "
                                         "ondas (5 dias ou mais), internações observadas da onda até 7 dias "
                                         "depois e as esperadas pela média dos dias não expostos do mês",
            "ondas_calor_defasagem.csv": "razão de taxas (RR) por defasagem de 0 a 7 dias e acumulada "
                                         "(quasi-Poisson com estratos de ano e mês e dia da semana)"})
    with open(os.path.join(pasta, "metadados.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    aqui = os.path.dirname(os.path.abspath(__file__))
    raiz = os.path.dirname(aqui)
    ap.add_argument("--raiz", default=raiz)
    ap.add_argument("--saida", default=os.path.join(raiz, "docs", "dados.json"))
    ap.add_argument("--exportacoes", default=os.path.join(raiz, "docs", "exportacoes"))
    a = ap.parse_args()
    sys.path.insert(0, aqui)
    import analise as an

    saida, series = gerar(an, a.raiz)
    exportar(saida, series, an, a.exportacoes)
    saida.pop("_analise_calor")
    with open(a.saida, "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, separators=(",", ":"))
    d = series["corrigida"]
    print(f"{a.saida}: {os.path.getsize(a.saida) / 1024:.0f} KB, {len(d)} dias, "
          f"{int(d.sum().sum())} internações (série corrigida); exportações em {a.exportacoes}")


if __name__ == "__main__":
    main()
