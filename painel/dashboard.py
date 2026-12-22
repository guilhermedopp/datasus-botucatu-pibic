"""Painel de internações (SIH/DATASUS) de residentes de Botucatu/SP, 2015-2025.

Rodar (da raiz do repositório):  streamlit run painel/dashboard.py
Os dados ficam em dados/original/ (extrator antigo) e dados/corrigida/ (extrator novo).
"""
import glob
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import analise as an

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
PASTA_ORIGINAL = an.pasta_original(RAIZ)
PASTA_CORRIGIDA = os.path.join(RAIZ, "dados", "corrigida")
ARQ_FAIXAS = os.path.join(PASTA_CORRIGIDA, "internacoes_mensal_detalhado.csv")
ARQ_POP = os.path.join(RAIZ, "dados", "populacao_botucatu.csv")
ALFA = 0.01  # nível do limiar de Poisson para dia atípico

st.set_page_config(page_title="Internações em Botucatu · SIH/DATASUS", page_icon="🏥",
                   layout="wide", initial_sidebar_state="collapsed")

# ── Tema e cores ───────────────────────────────────────────────────────────────
# Cores por doença: as 3 primeiras posições de uma paleta categórica validada para
# daltonismo (azul, laranja, verde-água), com tons próprios para o modo claro e o escuro.
# A cor segue a doença, nunca a posição: filtrar não repinta as que ficam.
ESCURO = getattr(getattr(st.context, "theme", None), "type", "light") == "dark"
COR = ({"resp": "#338ced", "cardio": "#e76624", "diarreicas": "#00a888"} if ESCURO else
       {"resp": "#257de0", "cardio": "#f47230", "diarreicas": "#00b894"})
# Escala sequencial de uma só cor por doença (claro = pouco, escuro = muito)
RAMPA = {
    "resp": ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"],
    "cardio": ["#fde3d3", "#f9b48c", "#f47230", "#c4521a", "#7f3210"],
    "diarreicas": ["#ccf3ea", "#7fdcc7", "#00b894", "#008a6f", "#005a48"],
}
ZERO = "#2b2d31" if ESCURO else "#eef0f3"   # célula de dia sem internação
GRADE = "rgba(255,255,255,0.08)" if ESCURO else "rgba(0,0,0,0.07)"
TEXTO_2 = "#9c9c9c" if ESCURO else "#666666"
MARCA_X = "#f5f5f5" if ESCURO else "#111111"

ORDEM = ["resp", "cardio", "diarreicas"]  # ordem de exibição
NOME = {"resp": "Respiratórias", "cardio": "Cardiovasculares", "diarreicas": "Diarreicas"}
CID = {"resp": "J00–J99", "cardio": "I00–I99", "diarreicas": "A00–A09"}
ICONE = {"resp": "🫁", "cardio": "🫀", "diarreicas": "🦠"}

DIAS_PT = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
MESES_PT = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
ESTACOES = [  # hemisfério Sul, datas aproximadas
    {'nome': 'Verão', 'cor': '#e6960a', 'ini': (1, 1), 'fim': (3, 20)},
    {'nome': 'Outono', 'cor': '#a0522d', 'ini': (3, 20), 'fim': (6, 21)},
    {'nome': 'Inverno', 'cor': '#4682b4', 'ini': (6, 21), 'fim': (9, 22)},
    {'nome': 'Primavera', 'cor': '#2e8b2e', 'ini': (9, 22), 'fim': (12, 21)},
    {'nome': 'Verão', 'cor': '#e6960a', 'ini': (12, 21), 'fim': (12, 31)},
]

st.markdown(f"""
<style>
.block-container {{padding-top: 1.6rem; max-width: 1400px;}}
.hero {{border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: .6rem;
        background: linear-gradient(120deg, rgba(37,125,224,.14), rgba(0,184,148,.10) 60%, rgba(244,114,48,.10));
        border: 1px solid rgba(127,127,127,.18);}}
.hero h1 {{font-size: clamp(1.35rem, 2.6vw, 2rem); margin: 0 0 .25rem 0; padding: 0;}}
.hero p {{margin: 0; opacity: .8; font-size: .95rem;}}
.chips {{margin-top: .6rem; display: flex; flex-wrap: wrap; gap: .4rem;}}
.chip {{display: inline-flex; align-items: center; gap: .35rem; padding: .15rem .6rem;
        border-radius: 999px; font-size: .82rem; border: 1px solid rgba(127,127,127,.25);}}
.dot {{width: .6rem; height: .6rem; border-radius: 50%; display: inline-block;}}
.nota {{font-size: .82rem; color: {TEXTO_2}; margin-top: -.4rem;}}
</style>
""", unsafe_allow_html=True)

CONFIG_GRAF = {"displaylogo": False, "locale": "pt-BR",
               "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def layout_base(fig: go.Figure, altura: int, legenda: bool = True) -> go.Figure:
    """Aparência comum: fundo transparente, grade discreta, números em pt-BR."""
    fig.update_layout(
        height=altura, margin=dict(l=10, r=10, t=40, b=10), separators=",.",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(font_size=13), showlegend=legenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor=GRADE, zeroline=False, rangemode="tozero")
    return fig


def milhar(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def dec(x: float, casas: int = 1) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def fmt_p(p: float) -> str:
    return "< 0,001" if p < 0.001 else dec(p, 3)


# ── Dados ──────────────────────────────────────────────────────────────────────
@st.cache_data
def carregar(pasta: str) -> pd.DataFrame:
    return an.carregar_serie(pasta)


SERIES = {"Original": PASTA_ORIGINAL}
if glob.glob(os.path.join(PASTA_CORRIGIDA, "botucatu_*.csv")):
    SERIES["Corrigida"] = PASTA_CORRIGIDA

base_original = carregar(PASTA_ORIGINAL)
if base_original.empty:
    st.error(f"Nenhum arquivo botucatu_ANO.csv encontrado em {PASTA_ORIGINAL}.")
    st.stop()

# ── Cabeçalho ──────────────────────────────────────────────────────────────────
anos_todos = sorted(base_original.index.year.unique())
chips = "".join(f'<span class="chip"><span class="dot" style="background:{COR[g]}"></span>'
                f'{NOME[g]} ({CID[g]})</span>' for g in ORDEM)
st.markdown(f"""
<div class="hero">
  <h1>Internações hospitalares em Botucatu/SP</h1>
  <p>Residentes de Botucatu internados pelo SUS · SIH/DATASUS · {anos_todos[0]}–{anos_todos[-1]} ·
     diagnóstico principal · Projeto PIBIC/CNPq (INPE)</p>
  <div class="chips">{chips}</div>
</div>
""", unsafe_allow_html=True)

# ── Filtros (uma linha acima de tudo; empilham no celular) ─────────────────────
f1, f2, f3, f4 = st.columns([2.2, 3, 1.4, 1.4], vertical_alignment="bottom")
grupos_sel = f1.pills("Doenças", ORDEM, selection_mode="multi", default=ORDEM,
                      format_func=lambda g: f"{ICONE[g]} {NOME[g]}", key="grupos")
nome_serie = f4.segmented_control(
    "Série", list(SERIES), default="Original", key="serie",
    help="Original: extrator antigo, usado no relatório (perde internações do fim de cada ano). "
         "Corrigida: extrator novo; aparece quando os CSVs dele estiverem em dados/corrigida/.")
nome_serie = nome_serie or "Original"
diario_total = carregar(SERIES[nome_serie])
anos_serie = sorted(diario_total.index.year.unique())
ini, fim = f2.select_slider("Período", options=anos_serie,
                            value=(anos_serie[0], anos_serie[-1]), key="periodo")
sem_covid = f3.toggle("Sem 2020–21", key="covid",
                      help="Tira 2020 e 2021 (pandemia de COVID-19) das contas de "
                           "sazonalidade e tendência.")

if not grupos_sel:
    st.info("Escolha pelo menos uma doença.")
    st.stop()
grupos_sel = [g for g in ORDEM if g in grupos_sel]
anos_sel = [a for a in anos_serie if ini <= a <= fim]
anos_conta = [a for a in anos_sel if not (sem_covid and a in an.ANOS_COVID)]
diario = diario_total[diario_total.index.year.isin(anos_sel)]
diario_conta = diario_total[diario_total.index.year.isin(anos_conta)]
serie_original = nome_serie == "Original"

if serie_original:
    st.caption("⚠️ Série original: o extrator antigo perde parte das internações do fim de "
               "cada ano (nenhum registro depois de 29/12), então novembro e dezembro aparecem "
               "abaixo do real.")


# ── Visão geral ────────────────────────────────────────────────────────────────
def cartoes():
    mensal = an.totais_mensais(diario)
    anual = an.totais_anuais(diario_conta)
    perfil = an.perfil_sazonal(diario_conta) if anos_conta else None
    for col, g in zip(st.columns(len(grupos_sel)), grupos_sel):
        delta, cor_delta = None, "off"
        if len(anual) > 2:
            mk = an.mann_kendall(anual[g].values, anual.index.values)
            delta = f"{dec(mk['theil_sen'])} por ano (p {fmt_p(mk['p'])})"
            cor_delta = "inverse" if mk["p"] < 0.05 else "off"
        with col:
            st.metric(
                label=f"{ICONE[g]} {NOME[g]} · {ini}–{fim}", value=milhar(diario[g].sum()),
                delta=delta, delta_color=cor_delta, border=True,
                chart_data=mensal[g].tolist(), chart_type="area",
                help="Total de internações no período. Abaixo do número: tendência anual pela "
                     "inclinação de Theil-Sen e p do Mann-Kendall (colorido só quando p < 0,05). "
                     "O gráfico mostra os totais de cada mês.")
            nota = f"{dec(diario[g].mean(), 2)} por dia, contando os dias sem internação"
            if perfil is not None:
                nota += f" · pico em {MESES_PT[int(perfil[(g, 'media')].idxmax()) - 1].lower()}"
            st.markdown(f'<div class="nota">{nota}</div>', unsafe_allow_html=True)


def aba_visao_geral():
    cartoes()
    st.markdown("#### Internações por mês")
    mensal = an.totais_mensais(diario)
    datas = pd.to_datetime(dict(year=mensal.index.get_level_values("ano"),
                                month=mensal.index.get_level_values("mes"), day=1))
    fig = go.Figure()
    for g in grupos_sel:
        fig.add_trace(go.Scatter(x=datas, y=mensal[g].values, name=NOME[g], mode="lines",
                                 line=dict(color=COR[g], width=2),
                                 hovertemplate=f"{NOME[g]}: %{{y}}<extra></extra>"))
    if ini <= 2021 and fim >= 2020:
        fig.add_vrect(x0="2020-03-01", x1="2021-12-31", fillcolor="rgba(127,127,127,.12)",
                      line_width=0, layer="below")
        fig.add_annotation(x="2021-01-15", y=1, yref="paper", text="COVID-19", showarrow=False,
                           font=dict(size=11, color=TEXTO_2), yanchor="bottom")
    layout_base(fig, 430)
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(
        hoverformat="%m/%Y", rangeslider=dict(visible=True, thickness=0.07),
        rangeselector=dict(buttons=[
            dict(count=1, label="1 ano", step="year", stepmode="backward"),
            dict(count=3, label="3 anos", step="year", stepmode="backward"),
            dict(step="all", label="Tudo")]))
    fig.update_yaxes(title_text="internações no mês")
    st.plotly_chart(fig, width="stretch", config=CONFIG_GRAF)
    st.caption("Arraste a barra de baixo ou use os botões para aproximar um trecho. "
               "Clique no nome de uma doença na legenda para escondê-la.")

    st.markdown("#### Total por ano")
    anual = an.totais_anuais(diario)
    fig2 = make_subplots(rows=1, cols=len(grupos_sel), subplot_titles=[NOME[g] for g in grupos_sel])
    for i, g in enumerate(grupos_sel, start=1):
        fig2.add_trace(go.Bar(x=anual.index, y=anual[g], marker=dict(color=COR[g], cornerradius=4),
                              hovertemplate="%{x}: %{y} internações<extra></extra>",
                              showlegend=False), row=1, col=i)
        fig2.update_xaxes(dtick=2 if len(anual) > 6 else 1, row=1, col=i)
    layout_base(fig2, 300, legenda=False)
    fig2.update_layout(bargap=0.25)
    st.plotly_chart(fig2, width="stretch", config=CONFIG_GRAF)
    st.caption("Cada doença tem a própria escala, porque as diarreicas são cerca de 40 vezes "
               "menos frequentes.")


# ── Calendário ─────────────────────────────────────────────────────────────────
def data_para_col(d: date, ano: int, fdow: int) -> float:
    return ((d - date(ano, 1, 1)).days + fdow) / 7


def col_row_para_data(col: int, row: int, ano: int, fdow: int):
    dia = col * 7 + row - fdow
    if 0 <= dia <= 365:
        d = date(ano, 1, 1) + timedelta(days=dia)
        return d if d.year == ano else None
    return None


def heatmap_ano(atip: pd.DataFrame, ano: int, g: str, teto: int, data_dest: date | None):
    fdow = date(ano, 1, 1).weekday()
    a = atip[atip.index.year == ano]
    cols = ((a.index - pd.Timestamp(f"{ano}-01-01")).days + fdow) // 7
    rows = a.index.dayofweek
    n_cols = int(cols.max()) + 1
    z = np.full((7, n_cols), np.nan)
    texto = np.full((7, n_cols), "", dtype=object)
    ox, oy, otx = [], [], []
    for (d, r), c, row in zip(a.iterrows(), cols, rows):
        v = int(r["valor"])
        nota = ""
        if r["atipico"]:
            nota = (f"<br>⚠️ acima do esperado: média do mês {dec(r['lam'], 2)}/dia, "
                    f"limiar ≥ {int(r['limiar'])}")
            ox.append(c)
            oy.append(row)
            otx.append(f"{d:%d/%m/%Y}: {v} internações")
        z[row][c] = v
        texto[row][c] = f"<b>{d:%d/%m/%Y}</b> ({DIAS_PT[row]})<br>{NOME[g]}: {v}{nota}"

    r = RAMPA[g]
    escala = [[0, ZERO], [1e-6, r[0]]] + [[k / (len(r) - 1), r[k]] for k in range(1, len(r))]
    fig = go.Figure(go.Heatmap(
        z=z, text=texto, hovertemplate="%{text}<extra></extra>", colorscale=escala,
        zmin=0, zmax=teto, xgap=3, ygap=3, showscale=True,
        colorbar=dict(title=dict(text="casos", font=dict(size=10)), thickness=10, len=0.8)))
    if ox:
        fig.add_trace(go.Scatter(x=ox, y=oy, mode="markers", text=otx, showlegend=False,
                                 marker=dict(symbol="x-thin", size=10, line=dict(width=2.5, color=MARCA_X)),
                                 hovertemplate="⚠️ %{text}<extra>dia atípico</extra>"))
    # alvo invisível maior que a célula, para o clique selecionar a data
    yy, xx = np.where(~np.isnan(z))
    fig.add_trace(go.Scatter(x=xx, y=yy, mode="markers", showlegend=False, hoverinfo="skip",
                             marker=dict(size=16, color="rgba(0,0,0,0)")))
    for est in ESTACOES:  # faixa da estação acima do calendário
        c0 = data_para_col(date(ano, *est["ini"]), ano, fdow)
        c1 = min(data_para_col(date(ano, *est["fim"]), ano, fdow), n_cols - 0.5)
        fig.add_shape(type="line", x0=c0 - 0.5, x1=c1, y0=-0.85, y1=-0.85,
                      line=dict(color=est["cor"], width=5))
    for est in ESTACOES[:4]:
        c0 = data_para_col(date(ano, *est["ini"]), ano, fdow)
        c1 = data_para_col(date(ano, *est["fim"]), ano, fdow)
        fig.add_annotation(x=(c0 + c1) / 2, y=-1.45, text=est["nome"], showarrow=False,
                           font=dict(size=10, color=est["cor"]))
    tick_vals = [((pd.Timestamp(ano, m, 1) - pd.Timestamp(f"{ano}-01-01")).days + fdow) // 7
                 for m in range(1, 13)]
    if data_dest is not None and data_dest.year == ano:
        c_d = ((data_dest - date(ano, 1, 1)).days + fdow) // 7
        r_d = data_dest.weekday()
        fig.add_shape(type="rect", x0=c_d - 0.5, x1=c_d + 0.5, y0=r_d - 0.5, y1=r_d + 0.5,
                      line=dict(color="gold", width=3))
    fig.update_layout(
        height=250, margin=dict(l=10, r=10, t=10, b=30), separators=",.",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        dragmode=False, clickmode="event+select", showlegend=False,
        xaxis=dict(tickmode="array", tickvals=tick_vals, ticktext=MESES_PT, showgrid=False,
                   zeroline=False, range=[-0.5, n_cols - 0.5], fixedrange=True),
        yaxis=dict(tickmode="array", tickvals=list(range(7)), ticktext=DIAS_PT, showgrid=False,
                   zeroline=False, range=[6.6, -1.8], fixedrange=True),
    )
    return fig


def aba_calendario():
    c1, c2 = st.columns([1, 3], vertical_alignment="bottom")
    ano = c1.selectbox("Ano", anos_sel[::-1], key="ano_cal")
    if "data_sel" not in st.session_state or st.session_state.data_sel.year != ano:
        st.session_state.data_sel = date(ano, 1, 1)
    c2.caption("Cada quadrado é um dia; quanto mais escuro, mais internações. Cinza = nenhuma. "
               f"✕ = dia atípico: acima do que a distribuição de Poisson espera com a média "
               f"daquele mês (chance ≤ {ALFA:.0%}). Clique num dia para ver o detalhe abaixo. "
               "A barra colorida em cima marca a estação do ano.")
    for g in grupos_sel:
        atip = an.dias_atipicos(diario_total[g], ALFA)
        n = int(atip.loc[atip.index.year == ano, "atipico"].sum())
        total = diario_total.loc[diario_total.index.year == ano, g].sum()
        st.markdown(f"**{ICONE[g]} {NOME[g]}** · {milhar(total)} internações em {ano} · "
                    f"{n} dia(s) atípico(s)")
        ev = st.plotly_chart(
            heatmap_ano(atip, ano, g, max(int(diario_total[g].max()), 1), st.session_state.data_sel),
            on_select="rerun", selection_mode="points", key=f"cal_{g}_{ano}",
            config={"displaylogo": False, "displayModeBar": False})
        if ev and ev.selection and ev.selection.points:
            pt = ev.selection.points[0]
            x = pt.get("x") if isinstance(pt, dict) else getattr(pt, "x", None)
            y = pt.get("y") if isinstance(pt, dict) else getattr(pt, "y", None)
            if x is not None and y is not None:
                nova = col_row_para_data(int(round(x)), int(round(y)), ano, date(ano, 1, 1).weekday())
                if nova and nova != st.session_state.data_sel:
                    st.session_state.data_sel = nova
                    st.rerun()

    d = st.session_state.data_sel
    st.markdown(f"#### {DIAS_PT[d.weekday()]}, {d:%d/%m/%Y}")
    linha = diario_total.loc[pd.Timestamp(d)]
    mes = diario_total[(diario_total.index.year == d.year) & (diario_total.index.month == d.month)]
    for col, g in zip(st.columns(len(grupos_sel)), grupos_sel):
        col.metric(f"{ICONE[g]} {NOME[g]}", int(linha[g]), border=True,
                   delta=f"{dec(linha[g] - mes[g].mean())} vs. média do mês", delta_color="off")
    fig = go.Figure()
    for g in grupos_sel:
        fig.add_trace(go.Scatter(x=mes.index, y=mes[g], name=NOME[g], mode="lines+markers",
                                 line=dict(color=COR[g], width=2), marker=dict(size=8),
                                 hovertemplate=f"{NOME[g]}: %{{y}}<extra></extra>"))
    fig.add_vline(x=pd.Timestamp(d), line_width=2, line_dash="dot", line_color="goldenrod")
    layout_base(fig, 300)
    fig.update_layout(hovermode="x unified",
                      title=dict(text=f"{MESES_PT[d.month - 1]}/{d.year}, dia a dia", font=dict(size=14)))
    fig.update_xaxes(hoverformat="%d/%m")
    st.plotly_chart(fig, width="stretch", config=CONFIG_GRAF)


# ── Sazonalidade ───────────────────────────────────────────────────────────────
def aba_sazonalidade():
    if len(anos_conta) < 2:
        st.info("Escolha um período com pelo menos 2 anos.")
        return
    st.caption("Média de internações por dia em cada mês, somando os anos escolhidos e contando "
               "os dias sem internação como zero. A faixa vai do ano com a menor à do ano com a "
               "maior média naquele mês.")
    perfil = an.perfil_sazonal(diario_conta)
    fig = make_subplots(rows=1, cols=len(grupos_sel), subplot_titles=[NOME[g] for g in grupos_sel])
    for i, g in enumerate(grupos_sel, start=1):
        fig.add_trace(go.Scatter(x=MESES_PT + MESES_PT[::-1],
                                 y=list(perfil[(g, "max_anos")]) + list(perfil[(g, "min_anos")])[::-1],
                                 fill="toself", fillcolor=COR[g], opacity=0.15, line=dict(width=0),
                                 hoverinfo="skip", showlegend=False), row=1, col=i)
        fig.add_trace(go.Scatter(
            x=MESES_PT, y=perfil[(g, "media")], mode="lines+markers", showlegend=False,
            line=dict(color=COR[g], width=2), marker=dict(size=8),
            customdata=np.stack([perfil[(g, "min_anos")], perfil[(g, "max_anos")]], axis=1),
            hovertemplate="%{x}: %{y:.2f} por dia<br>entre %{customdata[0]:.2f} e "
                          "%{customdata[1]:.2f} nos anos<extra></extra>"), row=1, col=i)
    layout_base(fig, 360, legenda=False)
    fig.update_yaxes(title_text="internações por dia", row=1, col=1)
    st.plotly_chart(fig, width="stretch", config=CONFIG_GRAF)

    st.markdown("#### Cada mês de cada ano")
    g = st.segmented_control("Doença", grupos_sel, default=grupos_sel[0], key="g_mapa",
                             format_func=lambda k: f"{ICONE[k]} {NOME[k]}") or grupos_sel[0]
    mapa = diario_conta[g].groupby([diario_conta.index.year, diario_conta.index.month]).mean().unstack()
    r = RAMPA[g]
    fig_h = go.Figure(go.Heatmap(
        z=mapa.values, x=MESES_PT, y=[str(a) for a in mapa.index], xgap=2, ygap=2,
        colorscale=[[k / (len(r) - 1), c] for k, c in enumerate(r)],
        text=np.vectorize(lambda v: dec(v, 1))(mapa.values), texttemplate="%{text}",
        hovertemplate="%{x}/%{y}: %{z:.2f} internações por dia<extra></extra>",
        colorbar=dict(title=dict(text="por dia", font=dict(size=10)), thickness=10)))
    layout_base(fig_h, 70 + 30 * len(mapa), legenda=False)
    fig_h.update_yaxes(autorange="reversed", showgrid=False, rangemode="normal")
    st.plotly_chart(fig_h, width="stretch", config=CONFIG_GRAF)

    with st.expander("Comparar com o cálculo do relatório final (sem os dias com zero)"):
        st.caption("O relatório tirou da média os dias sem internação, o que infla os valores, "
                   "principalmente das diarreicas (91% dos dias com zero).")
        sz = an.perfil_sem_zeros(diario_conta)
        comp = pd.DataFrame({f"{NOME[k]} {t}": c for k in grupos_sel
                             for t, c in (("com zeros", perfil[(k, "media")]), ("sem zeros", sz[k]))})
        comp.index = MESES_PT
        st.dataframe(comp.style.format(lambda v: dec(v, 2)), width="stretch")


# ── Tendências ─────────────────────────────────────────────────────────────────
def aba_tendencias():
    if len(anos_conta) < 3:
        st.info("Escolha um período com pelo menos 3 anos.")
        return
    st.caption("Mann-Kendall (com correção de empates) e inclinação de Theil-Sen. O teste anual "
               "usa o total de cada ano. O sazonal (Hirsch et al., 1982) compara cada mês só com "
               "o mesmo mês dos outros anos.")
    anual = an.totais_anuais(diario_conta)
    mensal = an.totais_mensais(diario_conta)
    fig = make_subplots(rows=1, cols=len(grupos_sel), subplot_titles=[NOME[g] for g in grupos_sel])
    linhas = []
    for i, g in enumerate(grupos_sel, start=1):
        mk = an.mann_kendall(anual[g].values, anual.index.values)
        saz = an.mann_kendall_sazonal(mensal[g])
        fig.add_trace(go.Scatter(x=anual.index, y=anual[g], mode="lines+markers", showlegend=False,
                                 line=dict(color=COR[g], width=2), marker=dict(size=8),
                                 hovertemplate="%{x}: %{y} internações<extra></extra>"), row=1, col=i)
        fig.add_trace(go.Scatter(x=anual.index, y=mk["intercepto"] + mk["theil_sen"] * anual.index,
                                 mode="lines", showlegend=False, hoverinfo="skip",
                                 line=dict(color=TEXTO_2, dash="dash", width=1.5)), row=1, col=i)
        fig.update_xaxes(dtick=2 if len(anual) > 6 else 1, row=1, col=i)
        linhas.append({"Doença": NOME[g], "Anos": mk["n"], "Tau": dec(mk["tau"], 3),
                       "p (anual)": fmt_p(mk["p"]),
                       "Theil-Sen (internações/ano)": dec(mk["theil_sen"]),
                       "p (sazonal)": fmt_p(saz["p"]),
                       "Theil-Sen sazonal (internações/mês, por ano)": dec(saz["theil_sen"], 2)})
    layout_base(fig, 340, legenda=False)
    st.plotly_chart(fig, width="stretch", config=CONFIG_GRAF)
    st.caption("Linha tracejada: reta de Theil-Sen." +
               (" Os anos 2020 e 2021 estão fora das contas." if sem_covid else ""))
    st.dataframe(pd.DataFrame(linhas).set_index("Doença"), width="stretch")
    st.caption("Com poucos anos o teste anual tem pouco poder: p acima de 0,05 não prova que não "
               "há tendência. O teste sazonal supõe meses independentes; autocorrelação entre "
               "meses seguidos pode deixar o p menor do que deveria.")


# ── Taxas por faixa etária ─────────────────────────────────────────────────────
def aba_taxas():
    faixas, pop = an.carregar_faixas(ARQ_FAIXAS), an.carregar_populacao(ARQ_POP)
    faltam = []
    if faixas is None:
        faltam.append("`dados/corrigida/internacoes_mensal_detalhado.csv`, gerado pelo extrator novo, "
                      "que separa as internações por idade")
    if pop is None:
        faltam.append("`dados/populacao_botucatu.csv`, com a população de Botucatu por ano e faixa "
                      "etária nas colunas `ano;faixa;populacao` (faixa = `menor5`, `5a64`, "
                      "`65mais` ou `total`). Fonte sugerida: estimativas do DATASUS/IBGE")
    if faltam:
        st.info("Esta aba precisa de dois arquivos que ainda não estão no painel "
                "(populacao_botucatu.csv e internacoes_mensal_detalhado.csv):\n\n- "
                + "\n- ".join(faltam) + "\n\nOs CSVs atuais só têm a contagem por dia, sem idade.")
        return
    g = st.segmented_control("Doença", grupos_sel, default=grupos_sel[0], key="g_taxa",
                             format_func=lambda k: f"{ICONE[k]} {NOME[k]}") or grupos_sel[0]
    tx = an.taxas_por_faixa(faixas[faixas.index.year.isin(anos_conta)], pop, g).dropna(
        subset=["taxa_100mil"])
    if tx.empty:
        st.warning("Não há população informada para os anos e faixas escolhidos.")
        return
    rot = {**an.FAIXAS, "total": "Total"}
    fig = go.Figure()
    for faixa, parte in tx.groupby("faixa", sort=False):
        fig.add_trace(go.Scatter(x=parte["ano"], y=parte["taxa_100mil"], name=rot[faixa],
                                 mode="lines+markers", line=dict(width=2), marker=dict(size=8),
                                 hovertemplate=f"{rot[faixa]}: %{{y:.1f}} por 100 mil<extra></extra>"))
    layout_base(fig, 380)
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(title_text="por 100 mil habitantes")
    st.plotly_chart(fig, width="stretch", config=CONFIG_GRAF)
    linhas = []
    for faixa, parte in tx.groupby("faixa", sort=False):
        mk = an.mann_kendall(parte["taxa_100mil"].values, parte["ano"].values)
        linhas.append({"Faixa": rot[faixa], "Anos": mk["n"], "Tau": dec(mk["tau"], 3),
                       "p": fmt_p(mk["p"]), "Theil-Sen (por 100 mil/ano)": dec(mk["theil_sen"])})
    st.dataframe(pd.DataFrame(linhas).set_index("Faixa"), width="stretch")


# ── Dados e método ─────────────────────────────────────────────────────────────
def aba_dados():
    nivel = st.segmented_control("Tabela", ["Por mês", "Por ano", "Por dia"], default="Por mês",
                                 key="nivel") or "Por mês"
    if nivel == "Por dia":
        tab = diario[grupos_sel].copy()
        tab.index = tab.index.strftime("%Y-%m-%d")
    elif nivel == "Por ano":
        tab = an.totais_anuais(diario)[grupos_sel]
    else:
        tab = an.totais_mensais(diario)[grupos_sel]
        tab.index = [f"{a}-{m:02d}" for a, m in tab.index]
    tab = tab.rename(columns=NOME)
    st.dataframe(tab, width="stretch", height=360)
    st.download_button("Baixar esta tabela (CSV)", tab.to_csv(sep=";").encode("utf-8-sig"),
                       file_name=f"internacoes_botucatu_{nivel.split()[-1]}.csv", mime="text/csv")
    st.markdown(f"""
**Método**
- **Fonte:** SIH/SUS (DATASUS), arquivos RD de SP; residentes de Botucatu (`MUNIC_RES = 350750`);
  diagnóstico principal (`DIAG_PRINC`); data de internação (`DT_INTER`).
- **Grupos:** A00–A09 (diarreicas e infecciosas intestinais), I00–I99 (cardiovasculares),
  J00–J99 (respiratórias).
- **Série em uso:** {nome_serie.lower()}, {anos_serie[0]}–{anos_serie[-1]},
  {milhar(diario_total.sum().sum())} internações em {milhar(len(diario_total))} dias.
- **Dias sem internação:** entram como zero em todas as contas.
- **Dia atípico:** contagem ≥ menor k com P(X ≥ k) ≤ {ALFA:.0%}, X ~ Poisson(média diária do
  mesmo mês e ano).
- **Tendência:** Mann-Kendall com correção de empates e inclinação de Theil-Sen; versão sazonal
  de Hirsch et al. (1982) nos totais mensais.
- **Série original:** extrator antigo, que lia só os 12 arquivos do ano e perde internações do fim
  de cada ano. **Série corrigida:** extrator novo, que lê até 12 meses depois e tira AIH de longa
  permanência e repetidas.
""")


abas = st.tabs(["📊 Visão geral", "📅 Calendário", "🍂 Sazonalidade", "📈 Tendências",
                "👥 Taxas por idade", "🗂️ Dados e método"])
with abas[0]:
    aba_visao_geral()
with abas[1]:
    aba_calendario()
with abas[2]:
    aba_sazonalidade()
with abas[3]:
    aba_tendencias()
with abas[4]:
    aba_taxas()
with abas[5]:
    aba_dados()
