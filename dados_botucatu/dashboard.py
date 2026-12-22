"""Painel de internações (SIH/DATASUS) de residentes de Botucatu/SP, 2015-2025.

Rodar:  streamlit run dashboard.py
(funciona de qualquer pasta; os dados ficam em dados/ ao lado deste arquivo)
"""
import glob
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import analise as an

BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_ORIGINAL = an.pasta_original(BASE)
PASTA_CORRIGIDA = os.path.join(BASE, "dados", "corrigida")
ARQ_FAIXAS = os.path.join(PASTA_CORRIGIDA, "internacoes_diario.csv")
ARQ_POP = os.path.join(BASE, "dados", "populacao_botucatu.csv")
ALFA = 0.01  # nível do limiar de Poisson para dia atípico

st.set_page_config(page_title="Painel Epidemiológico - Botucatu", layout="wide")
st.title("Painel de Internações DATASUS — Botucatu")

GRUPOS = list(an.GRUPOS)  # diarreicas, cardio, resp
CFG = {
    "diarreicas": {
        "nome": an.GRUPOS["diarreicas"], "label": "Diarreicas", "icone": "🦠",
        "cor": [[0, '#fff5eb'], [0.25, '#fdd0a2'], [0.5, '#fd8d3c'], [0.75, '#e6550d'], [1, '#7f2704']],
        "cor_linha": "#e6550d",
    },
    "cardio": {
        "nome": an.GRUPOS["cardio"], "label": "Cardiovasculares", "icone": "🫀",
        "cor": [[0, '#f7f4f9'], [0.25, '#d4b9da'], [0.5, '#df65b0'], [0.75, '#ce1256'], [1, '#67001f']],
        "cor_linha": "#ce1256",
    },
    "resp": {
        "nome": an.GRUPOS["resp"], "label": "Respiratórias", "icone": "🫁",
        "cor": [[0, '#f7fbff'], [0.25, '#bdd7e7'], [0.5, '#6baed6'], [0.75, '#2171b5'], [1, '#08306b']],
        "cor_linha": "#2171b5",
    },
}
COR_LINHA = {CFG[g]["label"]: CFG[g]["cor_linha"] for g in GRUPOS}

DIAS_PT = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
MESES_PT = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

# Estações do hemisfério Sul (datas aproximadas fixas)
_CINZA_ESTACAO = 'rgba(120,120,120,0.12)'
ESTACOES = [
    {'nome': 'Verão',     'cor': _CINZA_ESTACAO, 'solida': '#e6960a', 'ini': (1, 1),   'fim': (3, 20)},
    {'nome': 'Outono',    'cor': _CINZA_ESTACAO, 'solida': '#a0522d', 'ini': (3, 20),  'fim': (6, 21)},
    {'nome': 'Inverno',   'cor': _CINZA_ESTACAO, 'solida': '#4682b4', 'ini': (6, 21),  'fim': (9, 22)},
    {'nome': 'Primavera', 'cor': _CINZA_ESTACAO, 'solida': '#2e8b2e', 'ini': (9, 22),  'fim': (12, 21)},
    {'nome': 'Verão',     'cor': _CINZA_ESTACAO, 'solida': '#e6960a', 'ini': (12, 21), 'fim': (12, 31)},
]
ESTACAO_COR = {e['nome']: e['solida'] for e in ESTACOES}


# ── Dados ──────────────────────────────────────────────────────────────────────
@st.cache_data
def carregar(pasta: str) -> pd.DataFrame:
    return an.carregar_serie(pasta)


def carregar_extras():
    return an.carregar_faixas(ARQ_FAIXAS), an.carregar_populacao(ARQ_POP)


SERIES = {"Original (relatório, extrator antigo)": PASTA_ORIGINAL}
if glob.glob(os.path.join(PASTA_CORRIGIDA, "botucatu_*.csv")):
    SERIES["Corrigida (extrator novo)"] = PASTA_CORRIGIDA

st.sidebar.header("Filtros")
nome_serie = st.sidebar.radio("Série de dados:", list(SERIES))
if len(SERIES) == 1:
    st.sidebar.caption("A série corrigida aparece aqui quando os CSVs do extrator novo "
                       "forem colocados em `dados/corrigida/`.")
diario = carregar(SERIES[nome_serie])
if diario.empty:
    st.error(f"Nenhum arquivo botucatu_ANO.csv encontrado em {SERIES[nome_serie]}.")
    st.stop()
serie_original = SERIES[nome_serie] == PASTA_ORIGINAL

anos = sorted(diario.index.year.unique())
ESCALA = {g: max(int(diario[g].max()), 1) for g in GRUPOS}

if "ano" not in st.session_state or st.session_state.ano not in anos:
    st.session_state.ano = anos[-1]
if "data_sel" not in st.session_state or st.session_state.data_sel.year not in anos:
    st.session_state.data_sel = date(st.session_state.ano, 1, 1)

ano_sb = st.sidebar.selectbox("Ano do calendário:", anos, index=anos.index(st.session_state.ano))
if ano_sb != st.session_state.ano:
    st.session_state.ano = ano_sb
    st.session_state.data_sel = date(ano_sb, 1, 1)
    st.rerun()
ano = st.session_state.ano
data_sel = st.session_state.data_sel
st.sidebar.markdown(f"**Data selecionada:**  \n{data_sel.strftime('%d/%m/%Y')}  \n"
                    f"{DIAS_PT[data_sel.weekday()]}, {MESES_PT[data_sel.month - 1]}")
st.sidebar.caption("Clique em uma célula do calendário para selecionar a data.")

if serie_original:
    st.warning("Série original: o extrator antigo lia só os arquivos do próprio ano e perde "
               "parte das internações do fim de cada ano (nenhum registro depois de 29/12). "
               "Novembro e dezembro aparecem abaixo do real em todas as abas.", icon="⚠️")


# ── Calendário ─────────────────────────────────────────────────────────────────
def data_para_col(d: date, ano: int, fdow: int) -> float:
    return ((d - date(ano, 1, 1)).days + fdow) / 7


def col_row_para_data(col: int, row: int, ano: int, fdow: int):
    dia = col * 7 + row - fdow
    if 0 <= dia <= 365:
        d = date(ano, 1, 1) + timedelta(days=dia)
        return d if d.year == ano else None
    return None


def montar_calendario(atip: pd.DataFrame, ano: int, label: str):
    """Matriz 7 × semanas do ano. `atip` vem de an.dias_atipicos (série com zeros)."""
    fdow = date(ano, 1, 1).weekday()
    a = atip[atip.index.year == ano]
    dia_do_ano = (a.index - pd.Timestamp(f"{ano}-01-01")).days
    cols = (dia_do_ano + fdow) // 7
    rows = a.index.dayofweek
    n_cols = int(cols.max()) + 1
    matriz = np.full((7, n_cols), np.nan)
    texto = np.full((7, n_cols), '', dtype=object)
    outliers = []
    for (d, r), c, row in zip(a.iterrows(), cols, rows):
        val = int(r['valor'])
        ds = d.strftime('%d/%m/%Y')
        nota = ''
        if r['atipico']:
            nota = (f"<br>⚠️ Dia atípico: esperado {r['lam']:.2f}/dia neste mês; "
                    f"limiar ≥ {int(r['limiar'])}")
            outliers.append((c, row, val, ds))
        matriz[row][c] = val
        texto[row][c] = f"<b>{ds}</b> ({DIAS_PT[row]}, {MESES_PT[d.month - 1]})<br>{label}: {val}{nota}"
    tick_vals, tick_texts = [], []
    for m in range(1, 13):
        doa = (pd.Timestamp(ano, m, 1) - pd.Timestamp(f"{ano}-01-01")).days
        tick_vals.append((doa + fdow) // 7)
        tick_texts.append(f"<b>{MESES_PT[m - 1]}</b>")
    return matriz, texto, outliers, tick_vals, tick_texts, fdow, n_cols


def criar_heatmap_ano(atip: pd.DataFrame, ano: int, g: str, data_dest: date | None = None):
    cfg = CFG[g]
    label = f"{cfg['icone']} {cfg['label']}"
    matriz, texto, outliers, tick_vals, tick_texts, fdow, n_cols = montar_calendario(atip, ano, label)
    fig = go.Figure()
    fig.add_shape(type='rect', x0=-0.5, x1=n_cols - 0.5, y0=4.5, y1=6.5,
                  fillcolor='rgba(0,0,0,0.05)', line_width=0, layer='below')
    fig.add_trace(go.Heatmap(
        z=matriz, text=texto, hovertemplate="%{text}<extra></extra>",
        colorscale=cfg['cor'], showscale=True, zmin=0, zmax=ESCALA[g], xgap=2, ygap=2,
        colorbar=dict(title=dict(text="Casos", font=dict(size=10, color='black')),
                      thickness=12, len=0.78, tickfont=dict(size=9, color='black')),
    ))
    if outliers:
        fig.add_trace(go.Scatter(
            x=[o[0] for o in outliers], y=[o[1] for o in outliers], mode='markers',
            marker=dict(symbol='x', size=9, color='white', line=dict(color='black', width=1.5)),
            text=[f"⚠️ {o[3]}: {o[2]} internações" for o in outliers],
            hovertemplate="%{text}<extra>Dia atípico</extra>", showlegend=False,
        ))
    sc_x, sc_y, sc_text = [], [], []
    for ri in range(7):
        for ci in range(n_cols):
            if not np.isnan(matriz[ri][ci]):
                sc_x.append(ci)
                sc_y.append(ri)
                sc_text.append(texto[ri][ci])
    fig.add_trace(go.Scatter(x=sc_x, y=sc_y, mode='markers',
                             marker=dict(size=14, color='rgba(0,0,0,0)', line=dict(width=0)),
                             text=sc_text, hovertemplate="%{text}<extra></extra>", showlegend=False))
    rotulos = {}
    for est in ESTACOES:
        c_ini = data_para_col(date(ano, *est['ini']), ano, fdow)
        c_fim = min(data_para_col(date(ano, *est['fim']), ano, fdow), n_cols - 0.5)
        fig.add_shape(type='rect', x0=c_ini - 0.5, x1=c_fim, y0=-0.5, y1=6.5,
                      fillcolor=est['cor'], line=dict(color=est['solida'], width=3), layer='above')
        if est['nome'] not in rotulos or c_fim - c_ini > rotulos[est['nome']][1] - rotulos[est['nome']][0]:
            rotulos[est['nome']] = (c_ini, c_fim, est['solida'])
    for nome, (x_ini, x_fim, solida) in rotulos.items():
        fig.add_annotation(x=(x_ini + x_fim) / 2, y=7.5, text=f"<b>{nome}</b>", showarrow=False,
                           font=dict(size=11, color='white'), bgcolor=solida, bordercolor=solida,
                           borderwidth=1, borderpad=3, xanchor='center', yanchor='top')
    for col_ini in tick_vals[1:]:
        fig.add_shape(type='line', x0=col_ini - 0.5, x1=col_ini - 0.5, y0=-0.5, y1=6.5,
                      line=dict(color='rgba(0,0,0,0.30)', width=1, dash='dot'), layer='above')
    if data_dest is not None and data_dest.year == ano:
        c_d = ((data_dest - date(ano, 1, 1)).days + fdow) // 7
        r_d = data_dest.weekday()
        fig.add_shape(type='rect', x0=c_d - 0.5, x1=c_d + 0.5, y0=r_d - 0.5, y1=r_d + 0.5,
                      line=dict(color='gold', width=3), layer='above')
    fig.update_layout(
        height=248, margin=dict(l=46, r=70, t=34, b=46),
        xaxis=dict(tickmode='array', tickvals=tick_vals, ticktext=tick_texts, side='top',
                   tickfont=dict(size=12, color='black'), showgrid=False, range=[-0.5, n_cols - 0.5]),
        yaxis=dict(tickmode='array', tickvals=list(range(7)),
                   ticktext=[f"<b>{d}</b>" if i >= 5 else d for i, d in enumerate(DIAS_PT)],
                   autorange='reversed', tickfont=dict(size=11, color='black'), showgrid=False,
                   range=[7.6, -0.5]),
        plot_bgcolor='#f0f2f6', paper_bgcolor='white', dragmode=False, clickmode='event+select',
    )
    return fig


def aba_calendario():
    st.subheader(f"Calendário de Internações — {ano}")
    st.caption(
        "Clique em qualquer célula para selecionar a data.  \n"
        f"✕ = dia atípico: contagem acima do esperado pela distribuição de Poisson, com a média "
        f"diária do mesmo mês e ano (probabilidade ≤ {ALFA:.0%} de ocorrer por acaso)  •  "
        "linhas pontilhadas = início de cada mês  •  faixa cinza em **Sáb/Dom** = fim de semana  •  "
        "borda colorida = estação do ano."
    )
    st.caption("A escala de cor de cada doença é fixa para todos os anos (teto = maior valor "
               "diário da série), para que a mesma cor represente sempre a mesma intensidade.")
    st.markdown("**Estações do ano (hemisfério Sul):** " + " &nbsp;&nbsp; ".join(
        f'<span style="background:{cor};color:white;padding:2px 8px;border-radius:4px;'
        f'font-size:0.85em;font-weight:600;">{nome}</span>' for nome, cor in ESTACAO_COR.items()),
        unsafe_allow_html=True)

    for g in GRUPOS:
        cfg = CFG[g]
        atip = an.dias_atipicos(diario[g], ALFA)
        n_atip = int(atip.loc[atip.index.year == ano, 'atipico'].sum())
        st.markdown(f"##### {cfg['icone']} {cfg['nome']} — {n_atip} dia(s) atípico(s) em {ano}")
        event = st.plotly_chart(
            criar_heatmap_ano(atip, ano, g, st.session_state.data_sel),
            on_select="rerun", key=f"cal_{g}_{ano}", selection_mode="points",
            config={'displaylogo': False, 'scrollZoom': False,
                    'modeBarButtonsToRemove': ['zoom2d', 'pan2d', 'zoomIn2d', 'zoomOut2d',
                                               'autoScale2d', 'lasso2d', 'toImage']},
        )
        if event and event.selection and event.selection.points:
            pt = event.selection.points[0]
            col_c = pt.get('x') if isinstance(pt, dict) else getattr(pt, 'x', None)
            row_c = pt.get('y') if isinstance(pt, dict) else getattr(pt, 'y', None)
            if col_c is not None and row_c is not None:
                nova = col_row_para_data(int(round(col_c)), int(round(row_c)), ano,
                                         date(ano, 1, 1).weekday())
                if nova and nova != st.session_state.data_sel:
                    st.session_state.data_sel = nova
                    st.rerun()

    st.divider()
    d = st.session_state.data_sel
    st.subheader(f"Internações em {d.strftime('%d/%m/%Y')} ({DIAS_PT[d.weekday()]})")
    linha = diario.loc[pd.Timestamp(d)]
    media_mes = diario[(diario.index.year == d.year) & (diario.index.month == d.month)].mean()
    for col_st, g in zip(st.columns(3), GRUPOS):
        col_st.metric(label=f"{CFG[g]['icone']} {CFG[g]['label']}", value=int(linha[g]),
                      delta=f"{linha[g] - media_mes[g]:+.1f} vs média do mês", delta_color="off")

    st.divider()
    st.subheader(f"Internações diárias — {MESES_PT[d.month - 1]}/{d.year}")
    mes = diario[(diario.index.year == d.year) & (diario.index.month == d.month)]
    longo = (mes.rename(columns={g: CFG[g]['label'] for g in GRUPOS})
             .rename_axis("Dia").reset_index()
             .melt(id_vars="Dia", var_name="Doença", value_name="Internações"))
    fig_m = px.line(longo, x="Dia", y="Internações", color="Doença", markers=True,
                    color_discrete_map=COR_LINHA)
    fig_m.add_vline(x=pd.Timestamp(d), line_width=2, line_dash='dash', line_color='goldenrod')
    fig_m.update_layout(legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1))
    st.plotly_chart(fig_m, width='stretch')
    st.caption("Os dias sem internação aparecem como zero na linha.")


# ── Sazonalidade ───────────────────────────────────────────────────────────────
def filtro_anos(chave: str) -> list[int]:
    c1, c2 = st.columns([3, 1])
    ini, fim = c1.select_slider("Anos:", options=anos, value=(anos[0], anos[-1]), key=f"anos_{chave}")
    sem_covid = c2.checkbox("Excluir 2020–2021 (COVID)", key=f"covid_{chave}")
    sel = [a for a in anos if ini <= a <= fim and not (sem_covid and a in an.ANOS_COVID)]
    if len(sel) < 2:
        st.info("Escolha pelo menos 2 anos.")
        return None
    return sel


def aba_sazonalidade():
    st.subheader("Perfil sazonal: média diária de internações por mês")
    st.caption("Média de todos os dias de cada mês nos anos escolhidos, contando os dias sem "
               "internação como zero. A faixa sombreada vai do ano com a menor à do ano com a "
               "maior média naquele mês.")
    sel = filtro_anos("saz")
    if sel is None:
        return
    perfil = an.perfil_sazonal(diario, sel)
    fig = make_subplots(rows=1, cols=3, subplot_titles=[CFG[g]['label'] for g in GRUPOS])
    for i, g in enumerate(GRUPOS, start=1):
        cor = CFG[g]['cor_linha']
        x = [MESES_PT[m - 1] for m in perfil.index]
        fig.add_trace(go.Scatter(x=x + x[::-1],
                                 y=list(perfil[(g, 'max_anos')]) + list(perfil[(g, 'min_anos')])[::-1],
                                 fill='toself', fillcolor=cor, opacity=0.15, line=dict(width=0),
                                 hoverinfo='skip', showlegend=False), row=1, col=i)
        fig.add_trace(go.Scatter(x=x, y=perfil[(g, 'media')], mode='lines+markers',
                                 line=dict(color=cor, width=3), name=CFG[g]['label'],
                                 hovertemplate="%{x}: %{y:.2f} internações/dia<extra></extra>",
                                 showlegend=False), row=1, col=i)
        fig.update_yaxes(title_text="internações/dia" if i == 1 else None, rangemode='tozero',
                         row=1, col=i)
    fig.update_layout(height=380, margin=dict(t=40, b=20))
    st.plotly_chart(fig, width='stretch')

    tabela = pd.DataFrame({CFG[g]['label']: perfil[(g, 'media')] for g in GRUPOS})
    tabela.index = MESES_PT
    st.dataframe(tabela.style.format("{:.2f}"), width='stretch')

    st.markdown("##### Mês a mês em cada ano")
    g = st.selectbox("Doença:", GRUPOS, format_func=lambda k: CFG[k]['label'], index=2, key="g_mapa")
    d = diario[diario.index.year.isin(sel)]
    mapa = d[g].groupby([d.index.year, d.index.month]).mean().unstack()
    fig_h = px.imshow(mapa.values, x=MESES_PT, y=[str(a) for a in mapa.index], aspect='auto',
                      color_continuous_scale=[c[1] for c in CFG[g]['cor']],
                      labels=dict(color="internações/dia"), text_auto='.1f')
    fig_h.update_layout(height=60 + 32 * len(mapa), margin=dict(t=10, b=10))
    st.plotly_chart(fig_h, width='stretch')

    with st.expander("Comparação com o cálculo do relatório final (sem os dias com zero)"):
        st.caption("O relatório calculou a média só dos dias que tiveram internação. Isso "
                   "infla os valores, principalmente das diarreicas (91% dos dias têm zero).")
        sz = an.perfil_sem_zeros(diario[diario.index.year.isin(sel)])
        comp = pd.DataFrame({f"{CFG[g]['label']} {tipo}": col
                             for g in GRUPOS
                             for tipo, col in (("(com zeros)", perfil[(g, 'media')]),
                                               ("(sem zeros)", sz[g]))})
        comp.index = MESES_PT
        st.dataframe(comp.style.format("{:.2f}"), width='stretch')


# ── Tendências ─────────────────────────────────────────────────────────────────
def milhar(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def fmt_p(p: float) -> str:
    return "< 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")


def aba_tendencias():
    st.subheader("Tendência dos totais de internação")
    st.caption("Mann-Kendall (com correção de empates) e inclinação de Theil-Sen. O teste anual "
               "usa os totais de cada ano (n = número de anos). O teste sazonal (Hirsch et al., "
               "1982) compara cada mês só com o mesmo mês dos outros anos, então usa os 12 meses "
               "de cada ano sem misturar a sazonalidade com a tendência.")
    sel = filtro_anos("tend")
    if sel is None:
        return
    d = diario[diario.index.year.isin(sel)]
    anual = an.totais_anuais(d)
    mensal = an.totais_mensais(d)

    linhas = []
    fig = make_subplots(rows=1, cols=3, subplot_titles=[CFG[g]['label'] for g in GRUPOS])
    for i, g in enumerate(GRUPOS, start=1):
        mk = an.mann_kendall(anual[g].values, anual.index.values)
        saz = an.mann_kendall_sazonal(mensal[g])
        cor = CFG[g]['cor_linha']
        fig.add_trace(go.Scatter(x=anual.index, y=anual[g], mode='lines+markers',
                                 line=dict(color=cor, width=2), showlegend=False,
                                 hovertemplate="%{x}: %{y} internações<extra></extra>"), row=1, col=i)
        fig.add_trace(go.Scatter(x=anual.index, y=mk['intercepto'] + mk['theil_sen'] * anual.index,
                                 mode='lines', line=dict(color='black', dash='dash', width=1.5),
                                 showlegend=False, hoverinfo='skip'), row=1, col=i)
        fig.update_xaxes(dtick=2, row=1, col=i)
        linhas.append({
            "Doença": CFG[g]['label'],
            "n (anos)": mk['n'],
            "Tau": round(mk['tau'], 3),
            "p (anual)": fmt_p(mk['p']),
            "Theil-Sen (internações/ano)": round(mk['theil_sen'], 1),
            "p (sazonal)": fmt_p(saz['p']),
            "Theil-Sen sazonal (internações/mês por ano)": round(saz['theil_sen'], 2),
        })
    fig.update_layout(height=360, margin=dict(t=40, b=20))
    st.plotly_chart(fig, width='stretch')
    st.caption("Linha tracejada = reta de Theil-Sen.")
    st.dataframe(pd.DataFrame(linhas).set_index("Doença"), width='stretch')
    st.caption("Com poucos anos o teste anual tem pouco poder; um p acima de 0,05 não mostra "
               "ausência de tendência. O teste sazonal supõe meses independentes entre si; "
               "autocorrelação entre meses seguidos pode deixar o p menor do que deveria.")
    if serie_original:
        st.caption("Na série original, o corte de dezembro tira uma parte parecida de todos os "
                   "anos, então afeta pouco a tendência, mas reduz os totais.")

    st.markdown("##### Totais mensais")
    longo = (mensal.rename(columns={g: CFG[g]['label'] for g in GRUPOS}).reset_index())
    longo["Mês"] = pd.to_datetime(dict(year=longo["ano"], month=longo["mes"], day=1))
    longo = longo.drop(columns=["ano", "mes"]).melt(id_vars="Mês", var_name="Doença",
                                                     value_name="Internações")
    fig_m = px.line(longo, x="Mês", y="Internações", color="Doença", color_discrete_map=COR_LINHA)
    fig_m.update_layout(legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1))
    st.plotly_chart(fig_m, width='stretch')
    st.download_button("Baixar totais anuais (CSV)", anual.to_csv(sep=";").encode("utf-8-sig"),
                       file_name="totais_anuais.csv", mime="text/csv")


# ── Taxas por faixa etária ─────────────────────────────────────────────────────
def aba_taxas():
    st.subheader("Internações por 100 mil habitantes, por faixa etária")
    faixas, pop = carregar_extras()
    faltam = []
    if faixas is None:
        faltam.append("`dados/corrigida/internacoes_diario.csv`, gerado pelo extrator novo "
                      "(`01_internacoes_diarias.py`), que separa as internações por idade")
    if pop is None:
        faltam.append("`dados/populacao_botucatu.csv`, com a população de Botucatu por ano e "
                      "faixa etária, nas colunas `ano;faixa;populacao` (faixa = `menor5`, `5a64`, "
                      "`65mais` ou `total`). Fonte sugerida: estimativas populacionais do "
                      "DATASUS/IBGE por município e faixa etária")
    if faltam:
        st.info("Esta aba precisa de dois arquivos que ainda não estão no painel:\n\n- "
                + "\n- ".join(faltam)
                + "\n\nOs CSVs do repositório só têm a contagem por dia, sem idade.")
        return
    g = st.selectbox("Doença:", GRUPOS, format_func=lambda k: CFG[k]['label'], index=2, key="g_taxa")
    tx = an.taxas_por_faixa(faixas, pop, g)
    if tx.empty or tx["taxa_100mil"].isna().all():
        st.warning("Não há população informada para os anos e faixas desta série.")
        return
    tx["Faixa"] = tx["faixa"].map({**an.FAIXAS, "total": "Total"})
    fig = px.line(tx.dropna(subset=["taxa_100mil"]), x="ano", y="taxa_100mil", color="Faixa",
                  markers=True, labels={"ano": "Ano", "taxa_100mil": "por 100 mil hab."})
    st.plotly_chart(fig, width='stretch')
    linhas = []
    for faixa, parte in tx.dropna(subset=["taxa_100mil"]).groupby("Faixa"):
        mk = an.mann_kendall(parte["taxa_100mil"].values, parte["ano"].values)
        linhas.append({"Faixa": faixa, "n (anos)": mk['n'], "Tau": round(mk['tau'], 3),
                       "p": fmt_p(mk['p']), "Theil-Sen (por 100 mil/ano)": round(mk['theil_sen'], 1)})
    st.dataframe(pd.DataFrame(linhas).set_index("Faixa"), width='stretch')
    st.dataframe(tx.pivot_table(index="ano", columns="Faixa", values="taxa_100mil").round(1),
                 width='stretch')


# ── Sobre ──────────────────────────────────────────────────────────────────────
def aba_sobre():
    st.subheader("Sobre os dados")
    st.markdown(f"""
- **Fonte:** SIH/SUS (DATASUS), arquivos RD de SP. Residentes de Botucatu/SP (`MUNIC_RES = 350750`),
  diagnóstico principal (`DIAG_PRINC`), data de internação (`DT_INTER`).
- **Grupos:** A00–A09 (diarreicas e infecciosas intestinais), I00–I99 (cardiovasculares),
  J00–J99 (respiratórias).
- **Série em uso:** {nome_serie}, {anos[0]}–{anos[-1]}, {milhar(len(diario))} dias
  ({milhar(int(diario.sum().sum()))} internações).
- **Dias sem internação:** entram como zero em todos os cálculos.
- **Dia atípico:** contagem do dia ≥ menor valor k com P(X ≥ k) ≤ {ALFA:.0%}, X ~ Poisson(média
  diária do mesmo mês e ano).
- **Série original:** gerada pelo extrator antigo, que lia só os 12 arquivos do ano e perde
  internações do fim de cada ano faturadas no ano seguinte. **Série corrigida:** extrator novo,
  que lê até 12 meses depois e tira AIH de longa permanência e repetidas.
""")
    resumo = pd.DataFrame({
        "Internações": diario.sum(),
        "Média por dia (com zeros)": diario.mean().round(2),
        "Dias com zero (%)": ((diario == 0).mean() * 100).round(1),
        "Último dia com registro": [diario.index[diario[g] > 0].max().strftime('%d/%m/%Y') for g in diario],
    })
    resumo.index = [CFG[g]['label'] for g in resumo.index]
    st.dataframe(resumo, width='stretch')


abas = st.tabs(["📅 Calendário", "📈 Sazonalidade", "📉 Tendências",
                "👥 Taxas por faixa etária", "ℹ️ Sobre os dados"])
with abas[0]:
    aba_calendario()
with abas[1]:
    aba_sazonalidade()
with abas[2]:
    aba_tendencias()
with abas[3]:
    aba_taxas()
with abas[4]:
    aba_sobre()
