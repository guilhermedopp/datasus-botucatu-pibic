"""Compara as ondas de calor e o modelo com defasagem entre as estações do INMET próximas de Botucatu.

Lê dados/clima/tmax_estacoes_proximas.csv (gerado por clima/baixar_inmet.py) e a série corrigida de
internações. Para cada estação, e para a principal com a falha preenchida por outra, calcula a
referência da estação (2015–2025), as ondas (5 dias quentes seguidos ou mais) e o RR acumulado de
0 a 7 dias. Também mede a concordância dos dias quentes entre duas estações nos dias em que as duas
têm dado. Rode da raiz:
    python validacao/comparar_estacoes.py [--principal A741] [--preencher A705]
Saída: validacao/comparacao_estacoes.md

A linha da principal (A741 Barra Bonita) usa a série como clima/baixar_inmet.py a monta quando ela
é a principal: dias sem dado preenchidos pela estação seguinte mais próxima (A725 Avaré, opção
--preencher-principal). Esse é o número usado no artigo (6 ondas, decisão de 22/12/2026). A versão
sem preenchimento aparece numa nota, com os dias em que as duas diferem.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "painel"))
import analise as an  # noqa: E402
import ondas_calor as oc  # noqa: E402

DESF = {"resp": "Resp.", "cardio": "Cardio.", "cardiorresp": "Cardiorresp."}


def preencher(p, s):
    dif = (p - s).dropna()
    desvio = dif.groupby(dif.index.month).mean()
    est = s + pd.Series(s.index.month, index=s.index).map(desvio)
    return p.fillna(est.round(1))  # como clima/baixar_inmet.py


def resumo(nome, tmax, internacoes):
    t = pd.DataFrame({"tmax": tmax})
    a = oc.analisar(t, None, internacoes)
    ep = a["episodios"]
    ondas = ep[ep["dias"] >= oc.DIAS_ONDA]
    periodo = tmax.loc["2015":"2025"]
    linha = {"série": nome, "cobertura": f"{periodo.notna().mean():.1%}", "ondas": len(ondas),
             "dias em onda": int(ondas["dias"].sum()), "datas": "; ".join(f"{i:%d/%m/%Y} ({n} d)" for i, n in zip(ondas["inicio"], ondas["dias"]))}
    for g in DESF:
        m = a["modelos"]["onda"][g]
        linha[DESF[g]] = "–" if m is None else f"{m['acumulado']['rr']:.2f} ({m['acumulado']['inf']:.2f}–{m['acumulado']['sup']:.2f})"
    return linha, a


def concordancia(a1, a2):
    q1, q2 = a1["quente"].loc["2015":"2025"], a2["quente"].loc["2015":"2025"]
    ok = q1.notna() & q2.notna()
    x, y = q1[ok].astype(int), q2[ok].astype(int)
    po = (x == y).mean()
    pe = x.mean() * y.mean() + (1 - x.mean()) * (1 - y.mean())
    o1, o2 = a1["onda"].loc["2015":"2025"][ok] == 1, a2["onda"].loc["2015":"2025"][ok] == 1
    return {"dias comparados": int(ok.sum()), "dias quentes nas duas": int((x & y).sum()),
            "só na 1ª": int((x & ~y.astype(bool)).sum()), "só na 2ª": int((~x.astype(bool) & y).sum()),
            "kappa": (po - pe) / (1 - pe) if pe < 1 else float("nan"),
            "dias em onda nas duas": int((o1 & o2).sum()), "em onda só na 1ª": int((o1 & ~o2).sum()),
            "em onda só na 2ª": int((~o1 & o2).sum())}


def nota_sem_preenchimento(cod, cod_p, usada, bruta):
    """Ondas que só aparecem (ou só somem) sem o preenchimento e os dias que mudam de lado do limiar."""
    o_u = usada["episodios"][usada["episodios"]["dias"] >= oc.DIAS_ONDA]
    o_b = bruta["episodios"][bruta["episodios"]["dias"] >= oc.DIAS_ONDA]
    chave = lambda o: {(i, f) for i, f in zip(o["inicio"], o["fim"])}  # noqa: E731
    so_b, so_u = chave(o_b) - chave(o_u), chave(o_u) - chave(o_b)
    out = ["", f"## {cod} sem preenchimento", ""]
    if not so_b and not so_u:
        return out + [f"Sem o preenchimento por {cod_p}, as ondas de {cod} são as mesmas."]
    out.append(f"Sem o preenchimento por {cod_p}, {cod} tem {len(o_b)} ondas em vez de {len(o_u)}. "
               "A referência (média das máximas do mês) muda um pouco quando os dias preenchidos entram "
               "na média, e dias perto do limiar mudam de lado:")
    out.append("")
    for ini, fim in sorted(so_b | so_u):
        dias = pd.date_range(ini, fim)
        mudam = [d for d in dias if usada["quente"].get(d) != bruta["quente"].get(d)]
        lim_u = usada["ref"][ini.month] + oc.LIMIAR_C
        lim_b = bruta["ref"][ini.month] + oc.LIMIAR_C
        lado = "só sem preenchimento" if (ini, fim) in so_b else "só com preenchimento"
        txt = ", ".join(f"{d:%d/%m/%Y} ({usada['tmax'][d]:.1f} °C)" for d in mudam) or "nenhum dia"
        out.append(f"- Onda de {ini:%d/%m/%Y} a {fim:%d/%m/%Y} ({len(dias)} dias), {lado}. Limiar do mês: "
                   f"{lim_b:.2f} °C sem e {lim_u:.2f} °C com preenchimento. Dias que mudam: {txt}.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--principal", default="A741")
    ap.add_argument("--preencher", default="A705")
    ap.add_argument("--preencher-principal", default="A725",
                    help="estação que preenche a principal na linha dela (como no baixar_inmet.py)")
    ap.add_argument("--entrada", default=os.path.join(RAIZ, "dados", "clima", "tmax_estacoes_proximas.csv"))
    ap.add_argument("--saida", default=os.path.join(RAIZ, "validacao", "comparacao_estacoes.md"))
    a = ap.parse_args()
    t = pd.read_csv(a.entrada, parse_dates=["data"], index_col="data")
    internacoes = an.carregar_serie(os.path.join(RAIZ, "dados", "corrigida"))
    linhas, res = [], {}
    for c in t.columns:
        if c == a.principal and a.preencher_principal in t.columns:
            serie = preencher(t[c], t[a.preencher_principal])
            l, r = resumo(f"{c} (preenchida por {a.preencher_principal})", serie, internacoes)
        else:
            l, r = resumo(c, t[c], internacoes)
        linhas.append(l)
        res[c] = r
    # a principal sem preenchimento, para a nota
    _, bruta = resumo(a.principal, t[a.principal], internacoes)
    combo = f"{a.principal} + {a.preencher} na falha"
    l, r = resumo(combo, preencher(t[a.principal], t[a.preencher]), internacoes)
    linhas.append(l)
    cc = concordancia(res[a.principal], res[a.preencher])
    col = ["série", "cobertura", "ondas", "dias em onda"] + list(DESF.values())
    out = ["# Comparação entre estações do INMET (ondas de calor)", "",
           "Gerado por `validacao/comparar_estacoes.py`. RR acumulado de 0 a 7 dias depois de dia em onda "
           "(quasi-Poisson, estratos de ano e mês, dia da semana); referência = média da própria estação.", "",
           "| " + " | ".join(col) + " |", "|" + "---|" * len(col)]
    out += ["| " + " | ".join(str(l[k]) for k in col) + " |" for l in linhas]
    out += ["", "## Datas das ondas", ""] + [f"- **{l['série']}:** {l['datas'] or 'nenhuma'}" for l in linhas]
    out += ["", f"## Concordância dos dias quentes: {a.principal} e {a.preencher}", "",
            f"Nos {cc['dias comparados']} dias em que as duas têm dado: {cc['dias quentes nas duas']} dias quentes nas duas, "
            f"{cc['só na 1ª']} só em {a.principal}, {cc['só na 2ª']} só em {a.preencher} (kappa {cc['kappa']:.2f}). "
            f"Dias em onda: {cc['dias em onda nas duas']} nas duas, {cc['em onda só na 1ª']} só em {a.principal}, "
            f"{cc['em onda só na 2ª']} só em {a.preencher}."]
    out += nota_sem_preenchimento(a.principal, a.preencher_principal, res[a.principal], bruta)
    with open(a.saida, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
