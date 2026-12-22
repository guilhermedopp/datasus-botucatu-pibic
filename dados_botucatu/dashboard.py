import streamlit as st
import pandas as pd
import glob
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import date, timedelta

st.set_page_config(page_title="Painel Epidemiológico - Botucatu", layout="wide")
st.title("Painel de Internações DATASUS — Botucatu")

DOENCAS = [
    'Diarreicas e Infecciosas Intestinais (A00-A09)',
    'Cardiovasculares (I00-I99)',
    'Respiratórias (J00-J99)',
]

DOENCA_CONFIG = {
    DOENCAS[0]: {
        'cor': [[0, '#fff5eb'], [0.25, '#fdd0a2'], [0.5, '#fd8d3c'], [0.75, '#e6550d'], [1, '#7f2704']],
        'cor_linha': '#e6550d',
        'icone': '🦠',
        'label': 'Diarreicas',
        'key': 'diar',
    },
    DOENCAS[1]: {
        'cor': [[0, '#f7f4f9'], [0.25, '#d4b9da'], [0.5, '#df65b0'], [0.75, '#ce1256'], [1, '#67001f']],
        'cor_linha': '#ce1256',
        'icone': '🫀',
        'label': 'Cardiovasculares',
        'key': 'card',
    },
    DOENCAS[2]: {
        'cor': [[0, '#f7fbff'], [0.25, '#bdd7e7'], [0.5, '#6baed6'], [0.75, '#2171b5'], [1, '#08306b']],
        'cor_linha': '#2171b5',
        'icone': '🫁',
        'label': 'Respiratórias',
        'key': 'resp',
    },
}

DIAS_PT    = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom']
MESES_PT   = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
               'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

# Estações do hemisfério Sul (datas aproximadas fixas)
# 'cor' é o mesmo cinza para todas as estações — quem diferencia a estação é a
# borda grossa ('solida'), não o preenchimento do retângulo.
_CINZA_ESTACAO = 'rgba(120,120,120,0.12)'
ESTACOES = [
    {'nome': 'Verão',     'cor': _CINZA_ESTACAO, 'solida': '#e6960a', 'ini': (1,  1),  'fim': (3, 20)},
    {'nome': 'Outono',    'cor': _CINZA_ESTACAO, 'solida': '#a0522d', 'ini': (3, 20),  'fim': (6, 21)},
    {'nome': 'Inverno',   'cor': _CINZA_ESTACAO, 'solida': '#4682b4', 'ini': (6, 21),  'fim': (9, 22)},
    {'nome': 'Primavera', 'cor': _CINZA_ESTACAO, 'solida': '#2e8b2e', 'ini': (9, 22),  'fim': (12, 21)},
    {'nome': 'Verão',     'cor': _CINZA_ESTACAO, 'solida': '#e6960a', 'ini': (12, 21), 'fim': (12, 31)},
]

# Mapa nome → cor sólida (para a legenda e para os chips no calendário)
ESTACAO_COR = {e['nome']: e['solida'] for e in ESTACOES}


# ── Dados ──────────────────────────────────────────────────────────────────────
@st.cache_data
def carregar_dados() -> pd.DataFrame:
    arquivos = glob.glob('botucatu_*.csv')
    dfs = [pd.read_csv(a, sep=';') for a in arquivos]
    if not dfs:
        return pd.DataFrame()
    df = pd.concat(dfs, ignore_index=True)
    df['DATA_EXATA'] = pd.to_datetime(df['DATA_EXATA'])
    return df


df = carregar_dados()
if df.empty:
    st.error("Nenhum arquivo 'botucatu_ANO.csv' encontrado nesta pasta.")
    st.stop()

anos = sorted(df['DATA_EXATA'].dt.year.unique())

# Teto de cor fixo por doença, igual para todos os anos — usa o maior valor já
# registrado para aquela doença (histórico completo) para que a mesma cor
# signifique a mesma intensidade em qualquer ano exibido.
ESCALA_DOENCA = {
    doenca: max(int(df.loc[df['GRUPO_DOENCA'] == doenca, 'Total_Internacoes_Dia'].max()), 1)
    for doenca in DOENCAS
}


# ── Session state ──────────────────────────────────────────────────────────────
if 'ano' not in st.session_state:
    st.session_state.ano = anos[-1]
if 'data_sel' not in st.session_state:
    st.session_state.data_sel = date(st.session_state.ano, 1, 1)


# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.header("Filtros")
ano_sb = st.sidebar.selectbox("Ano:", anos, index=anos.index(st.session_state.ano))

if ano_sb != st.session_state.ano:
    st.session_state.ano = ano_sb
    st.session_state.data_sel = date(ano_sb, 1, 1)
    st.rerun()

ano      = st.session_state.ano
data_sel = st.session_state.data_sel

st.sidebar.markdown(
    f"**Data selecionada:**  \n"
    f"{data_sel.strftime('%d/%m/%Y')}  \n"
    f"{DIAS_PT[data_sel.weekday()]}, {MESES_PT[data_sel.month-1]}"
)
st.sidebar.caption("Clique em uma célula do calendário para selecionar a data.")

df_ano = df[df['DATA_EXATA'].dt.year == ano]


# ── Helpers ────────────────────────────────────────────────────────────────────
def primeiro_dia_offset(ano: int) -> int:
    """Weekday of Jan 1 (0=Mon, 6=Sun). Used to align calendar columns."""
    return date(ano, 1, 1).weekday()


def data_para_col(d: date, ano: int, fdow: int) -> float:
    dia_do_ano = (d - date(ano, 1, 1)).days
    return (dia_do_ano + fdow) / 7


def col_row_para_data(col: int, row: int, ano: int, fdow: int) -> date | None:
    dia = col * 7 + row - fdow
    if 0 <= dia <= 365:
        d = date(ano, 1, 1) + timedelta(days=dia)
        return d if d.year == ano else None
    return None


def montar_calendario(df_d: pd.DataFrame, ano: int, label: str = 'Internações'):
    """Build (7 × n_semanas) matrix and metadata for the year calendar heatmap."""
    fdow = primeiro_dia_offset(ano)

    datas  = pd.date_range(f"{ano}-01-01", f"{ano}-12-31")
    df_full = pd.DataFrame({'DATA_EXATA': datas})
    df_full = df_full.merge(df_d, on='DATA_EXATA', how='left')
    df_full['Total_Internacoes_Dia'] = df_full['Total_Internacoes_Dia'].fillna(0)

    df_full['dia_do_ano'] = (df_full['DATA_EXATA'] - pd.Timestamp(f"{ano}-01-01")).dt.days
    df_full['col'] = (df_full['dia_do_ano'] + fdow) // 7
    df_full['row'] = df_full['DATA_EXATA'].dt.dayofweek

    # Outlier threshold (mean + 2 SD of non-zero days)
    nz = df_full.loc[df_full['Total_Internacoes_Dia'] > 0, 'Total_Internacoes_Dia']
    media, std  = (nz.mean(), nz.std()) if len(nz) > 1 else (0, 0)
    limiar      = media + 2 * std

    n_cols  = int(df_full['col'].max()) + 1
    matriz  = np.full((7, n_cols), np.nan)
    texto   = np.full((7, n_cols), '', dtype=object)
    outliers = []  # list of (col, row, val, data_str)

    for _, r in df_full.iterrows():
        c   = int(r['col'])
        row = int(r['row'])
        val = int(r['Total_Internacoes_Dia'])
        ds  = r['DATA_EXATA'].strftime('%d/%m/%Y')
        dia_str = DIAS_PT[row]
        mes_str = MESES_PT[r['DATA_EXATA'].month - 1]
        nota = ''
        if val > limiar and limiar > 0:
            nota = f'<br>⚠️ Outlier (limiar: {limiar:.0f})'
            outliers.append((c, row, val, ds))
        matriz[row][c]  = val
        texto[row][c]   = f"<b>{ds}</b> ({dia_str}, {mes_str})<br>{label}: {val}{nota}"

    # X-axis tick positions for month names (col boundaries used to draw separators)
    tick_vals, tick_texts, mes_col_inicio = [], [], []
    for m in range(1, 13):
        primeiro   = pd.Timestamp(ano, m, 1)
        doa        = (primeiro - pd.Timestamp(f"{ano}-01-01")).days
        col_ini    = (doa + fdow) // 7
        tick_vals.append(col_ini)
        tick_texts.append(f"<b>{MESES_PT[m - 1]}</b>")
        mes_col_inicio.append(col_ini)

    return matriz, texto, outliers, tick_vals, tick_texts, fdow, n_cols, media, std, mes_col_inicio


def criar_heatmap_ano(df_d: pd.DataFrame, ano: int, doenca: str, data_dest: date | None = None):
    cfg = DOENCA_CONFIG[doenca]
    label = f"{cfg['icone']} {cfg['label']}"
    matriz, texto, outliers, tick_vals, tick_texts, fdow, n_cols, media, std, mes_col_inicio = montar_calendario(df_d, ano, label)

    fig = go.Figure()

    # ── Faixa de fim de semana (Sáb/Dom) — realça as linhas 5 e 6 ──
    fig.add_shape(
        type='rect',
        x0=-0.5, x1=n_cols - 0.5,
        y0=4.5, y1=6.5,
        fillcolor='rgba(0,0,0,0.05)',
        line_width=0,
        layer='below',
    )

    # ── Heatmap principal ──
    fig.add_trace(go.Heatmap(
        z=matriz,
        text=texto,
        hovertemplate="%{text}<extra></extra>",
        colorscale=cfg['cor'],
        showscale=True,
        zmin=0,
        zmax=ESCALA_DOENCA[doenca],
        xgap=2, ygap=2,
        colorbar=dict(
            title=dict(text="Casos", font=dict(size=10, color='black')),
            thickness=12, len=0.78, tickfont=dict(size=9, color='black'),
        ),
    ))

    # ── Marcadores de outlier (✕ branco com borda preta) ──
    if outliers:
        fig.add_trace(go.Scatter(
            x=[o[0] for o in outliers],
            y=[o[1] for o in outliers],
            mode='markers',
            marker=dict(symbol='x', size=9, color='white',
                        line=dict(color='black', width=1.5)),
            text=[f"⚠️ {o[3]}: {o[2]} internações" for o in outliers],
            hovertemplate="%{text}<extra>Outlier</extra>",
            showlegend=False,
        ))

    # ── Scatter invisível para capturar cliques (heatmap não emite eventos de seleção de ponto) ──
    sc_x, sc_y, sc_text = [], [], []
    for ri in range(7):
        for ci in range(n_cols):
            if not np.isnan(matriz[ri][ci]):
                sc_x.append(ci)
                sc_y.append(ri)
                sc_text.append(texto[ri][ci])
    fig.add_trace(go.Scatter(
        x=sc_x, y=sc_y,
        mode='markers',
        marker=dict(size=14, color='rgba(0,0,0,0)', line=dict(width=0)),
        text=sc_text,
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    ))

    # ── Faixas das estações ──
    anotacoes_estacao: dict[str, tuple[float, float, str]] = {}  # nome → (x_ini, x_fim, solida)
    for est in ESTACOES:
        mi, di = est['ini']
        mf, df_ = est['fim']
        d_ini = date(ano, mi, di)
        d_fim = date(ano, mf, df_)
        c_ini = data_para_col(d_ini, ano, fdow)
        c_fim = min(data_para_col(d_fim, ano, fdow), n_cols - 0.5)
        fig.add_shape(
            type='rect',
            x0=c_ini - 0.5, x1=c_fim,
            y0=-0.5, y1=6.5,
            fillcolor=est['cor'],
            line=dict(color=est['solida'], width=3),
            layer='above',
        )
        # Guarda o trecho mais largo de cada estação para posicionar o rótulo
        largura = c_fim - c_ini
        if est['nome'] not in anotacoes_estacao or largura > (anotacoes_estacao[est['nome']][1] - anotacoes_estacao[est['nome']][0]):
            anotacoes_estacao[est['nome']] = (c_ini, c_fim, est['solida'])

    # Rótulos das estações como chips com fundo na cor sólida — a cor identifica a estação, não um ícone
    for nome, (x_ini, x_fim, solida) in anotacoes_estacao.items():
        x_mid = (x_ini + x_fim) / 2
        fig.add_annotation(
            x=x_mid, y=7.5,
            text=f"<b>{nome}</b>",
            showarrow=False,
            font=dict(size=11, color='white'),
            bgcolor=solida,
            bordercolor=solida,
            borderwidth=1,
            borderpad=3,
            xanchor='center', yanchor='top',
        )

    # ── Separadores verticais entre meses ──
    for col_ini in mes_col_inicio[1:]:
        fig.add_shape(
            type='line',
            x0=col_ini - 0.5, x1=col_ini - 0.5,
            y0=-0.5, y1=6.5,
            line=dict(color='rgba(0,0,0,0.30)', width=1, dash='dot'),
            layer='above',
        )

    # ── Destaque da data selecionada ──
    if data_dest is not None and data_dest.year == ano:
        doa = (data_dest - date(ano, 1, 1)).days
        c_d = (doa + fdow) // 7
        r_d = data_dest.weekday()
        fig.add_shape(
            type='rect',
            x0=c_d - 0.5, x1=c_d + 0.5,
            y0=r_d - 0.5, y1=r_d + 0.5,
            line=dict(color='gold', width=3),
            layer='above',
        )

    # Rótulos do eixo Y: sábado/domingo em negrito para destacar o fim de semana
    dias_ticktext = [f"<b>{d}</b>" if i >= 5 else d for i, d in enumerate(DIAS_PT)]

    fig.update_layout(
        height=248,
        margin=dict(l=46, r=70, t=34, b=46),
        xaxis=dict(
            tickmode='array', tickvals=tick_vals, ticktext=tick_texts,
            side='top', tickfont=dict(size=12, color='black'), showgrid=False,
            range=[-0.5, n_cols - 0.5],
        ),
        yaxis=dict(
            tickmode='array', tickvals=list(range(7)), ticktext=dias_ticktext,
            autorange='reversed', tickfont=dict(size=11, color='black'), showgrid=False,
            range=[7.6, -0.5],
        ),
        plot_bgcolor='#f0f2f6',
        paper_bgcolor='white',
        dragmode=False,
        clickmode='event+select',
    )
    return fig


# ── Seção 1 — Calendários anuais ───────────────────────────────────────────────
st.subheader(f"Calendário de Internações — {ano}")
st.caption(
    "Clique em qualquer célula para selecionar aquela data.  \n"
    "✕ = outlier (> média + 2 DP)  •  linhas pontilhadas cinza = início de cada mês  •  "
    "faixa cinza nas linhas **Sáb/Dom** = fim de semana  •  "
    "borda colorida grossa = estação do ano (cor indicada na legenda abaixo)."
)
st.caption(
    "A escala de cor de cada doença é fixa para todos os anos (teto = maior valor "
    "já registrado para aquela doença em 2015–2025), para que a mesma cor represente "
    "sempre a mesma intensidade ao comparar anos diferentes."
)

# Legenda de estações identificadas por cor (uma única vez para toda a seção)
_legenda_estacoes = " &nbsp;&nbsp; ".join(
    f'<span style="background:{cor};color:white;padding:2px 8px;border-radius:4px;'
    f'font-size:0.85em;font-weight:600;">{nome}</span>'
    for nome, cor in ESTACAO_COR.items()
)
st.markdown(
    f"**Estações do ano (hemisfério Sul):** {_legenda_estacoes}",
    unsafe_allow_html=True,
)

for doenca in DOENCAS:
    cfg = DOENCA_CONFIG[doenca]
    df_d = df_ano[df_ano['GRUPO_DOENCA'] == doenca][['DATA_EXATA', 'Total_Internacoes_Dia']].copy()

    st.markdown(f"##### {cfg['icone']} {doenca}")
    fig = criar_heatmap_ano(df_d, ano, doenca, data_sel)

    event = st.plotly_chart(
        fig,
        on_select="rerun",
        key=f"cal_{cfg['key']}_{ano}",
        selection_mode="points",
        config={
            'displaylogo': False,
            'scrollZoom': False,
            'modeBarButtonsToRemove': [
                'zoom2d', 'pan2d', 'zoomIn2d', 'zoomOut2d',
                'autoScale2d', 'lasso2d', 'toImage',
            ],
        },
    )

    # Process click → update selected date
    if event and event.selection and event.selection.points:
        pt     = event.selection.points[0]
        col_c  = pt.get('x') if isinstance(pt, dict) else getattr(pt, 'x', None)
        row_c  = pt.get('y') if isinstance(pt, dict) else getattr(pt, 'y', None)
        if col_c is not None and row_c is not None:
            fdow   = primeiro_dia_offset(ano)
            nova   = col_row_para_data(int(round(col_c)), int(round(row_c)), ano, fdow)
            if nova and nova != st.session_state.data_sel:
                st.session_state.data_sel = nova
                st.rerun()


# ── Seção 2 — Detalhe do dia ───────────────────────────────────────────────────
st.divider()
data_sel = st.session_state.data_sel
st.subheader(f"Internações em {data_sel.strftime('%d/%m/%Y')} ({DIAS_PT[data_sel.weekday()]})")

df_dia = df[df['DATA_EXATA'].dt.date == data_sel]
c1, c2, c3 = st.columns(3)
for col_st, doenca in zip([c1, c2, c3], DOENCAS):
    cfg  = DOENCA_CONFIG[doenca]
    row  = df_dia[df_dia['GRUPO_DOENCA'] == doenca]
    val  = int(row['Total_Internacoes_Dia'].values[0]) if not row.empty else 0
    col_st.metric(label=f"{cfg['icone']} {cfg['label']}", value=val)


# ── Seção 3 — Tendência mensal ─────────────────────────────────────────────────
st.divider()
st.subheader(f"Tendência Mensal — {MESES_PT[data_sel.month-1]}/{ano}")

df_mes = df[
    (df['DATA_EXATA'].dt.year  == ano) &
    (df['DATA_EXATA'].dt.month == data_sel.month)
]

if not df_mes.empty:
    fig_m = px.line(
        df_mes,
        x='DATA_EXATA', y='Total_Internacoes_Dia', color='GRUPO_DOENCA',
        markers=True,
        labels={
            'DATA_EXATA': 'Dia',
            'Total_Internacoes_Dia': 'Internações',
            'GRUPO_DOENCA': 'Doença',
        },
        color_discrete_map={d: DOENCA_CONFIG[d]['cor_linha'] for d in DOENCAS},
    )
    fig_m.add_vline(
        x=str(data_sel), line_width=2, line_dash='dash', line_color='goldenrod',
        annotation_text=data_sel.strftime('%d/%m'),
        annotation_position='top right',
    )
    fig_m.update_layout(
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
    )
    st.plotly_chart(fig_m, width='stretch')
else:
    st.info("Sem dados para este mês.")
