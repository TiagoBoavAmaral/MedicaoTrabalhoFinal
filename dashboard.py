"""
Dashboard — Assistentes de IA e Maturidade Profissional no Desenvolvimento de Software
PUC Minas · Medição e Experimentação em Engenharia de Software · 2º/2026
Integrantes: João Victor Filardi Souza Pinto, Kayque Allan Ribeiro Freitas,
             Leonardo de Freitas Viana e Tiago Boaventura Amaral.

Implementado estritamente conforme o protocolo pré-registrado (Parte 1)
e lendo diretamente os dados brutos coletados.
"""

import math
import pathlib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

# ─── Configuração da página ───────────────────────────────────────────────────
st.set_page_config(
    page_title="Survey - Assistentes de IA e Maturidade Profissional",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Caminhos e colunas do formulário ─────────────────────────────────────────
RAW_FILE = pathlib.Path(__file__).parent / "Assistentes de IA e maturidade profissional.csv"

COL_TIMESTAMP     = "Carimbo de data/hora"
COL_C0            = "Você concorda em participar?"
COL_T1            = "Você tem 18 anos ou mais?"
COL_T2            = "Você atua profissionalmente no Brasil em atividades de programação, inclusive em estágio?"
COL_T3            = "Você pertence à turma de Medição e Experimentação em que este trabalho será entregue?"
COL_T4            = "Nos últimos 30 dias, você usou um assistente de IA no trabalho para obter sugestões de código que pôde avaliar?"
COL_E1            = "Há quantos anos você atua profissionalmente em desenvolvimento de software? Inclua estágios com programação e use decimais para frações de ano. Use ponto (.) como separador decimal (ex.: 0.5 = 6 meses)."
COL_P1            = "Com o assistente de IA, concluí tarefas de programação em menos tempo."
COL_P2            = "Com o assistente de IA, consegui concluir mais tarefas no mesmo tempo."
COL_P3            = "Com o assistente de IA, precisei de menos esforço para concluir tarefas de programação."
COL_V1            = "Li e revisei o código sugerido antes de decidir se o usaria."
COL_V2            = "Testei o comportamento do código sugerido antes de decidir se o usaria."
COL_V3            = "Conferi se a sugestão respeitava os requisitos da tarefa antes de decidir se a usaria."
COL_A1            = "Para confirmar a leitura desta pergunta, selecione \u201cConcordo parcialmente\u201d."
COL_Q1            = "Descreva uma situação em que o uso ou a verificação de uma sugestão de IA afetou seu trabalho. Evite nomes, trechos de código e informações internas."

LIKERT_CONCORDANCIA_MAP = {
    "1 – Discordo totalmente": 1,
    "2 – Discordo parcialmente": 2,
    "3 – Nem concordo nem discordo": 3,
    "4 – Concordo parcialmente": 4,
    "5 – Concordo totalmente": 5,
}
LIKERT_FREQUENCIA_MAP = {
    "1 – Nunca": 1,
    "2 – Raramente": 2,
    "3 – Às vezes": 3,
    "4 – Frequentemente": 4,
    "5 – Sempre": 5,
}

LIKERT_CONCORDANCIA_ORD = list(LIKERT_CONCORDANCIA_MAP.keys())
LIKERT_FREQUENCIA_ORD   = list(LIKERT_FREQUENCIA_MAP.keys())

P_COLS = [COL_P1, COL_P2, COL_P3]
V_COLS = [COL_V1, COL_V2, COL_V3]

P_LABELS = [
    "P1 · Concluí tarefas em menos tempo",
    "P2 · Concluí mais tarefas no mesmo tempo",
    "P3 · Precisei de menos esforço",
]
V_LABELS = [
    "V1 · Li e revisei o código sugerido",
    "V2 · Testei o comportamento do código",
    "V3 · Conferi os requisitos da tarefa",
]

FAIXAS_EXP = ["< 2 anos", "2 a < 5 anos", "≥ 5 anos"]
DIVERGENT_COLORS = ["#d73027", "#fc8d59", "#fee090", "#91bfdb", "#4575b4"]


# ─── Funções auxiliares ───────────────────────────────────────────────────────
def parse_likert(series: pd.Series, mapping: dict) -> pd.Series:
    return pd.to_numeric(series.astype(str).str.strip().map(mapping), errors="coerce")


def parse_experiencia(series: pd.Series) -> pd.Series:
    return pd.to_numeric(
        series.astype(str).str.strip().str.replace(",", ".", regex=False),
        errors="coerce",
    )


def classificar_faixa_exp(anos: float) -> str | None:
    """Faixas definidas no protocolo: < 2, 2 a < 5 e >= 5 anos."""
    if pd.isna(anos):
        return None
    if anos < 2:
        return "< 2 anos"
    if anos < 5:
        return "2 a < 5 anos"
    return "≥ 5 anos"


def resumo_mediana_iqr(series: pd.Series) -> dict:
    s = series.dropna()
    if s.empty:
        return {"n": 0, "mediana": None, "q1": None, "q3": None, "iqr": None, "min": None, "max": None}
    q1 = float(s.quantile(0.25))
    q3 = float(s.quantile(0.75))
    return {
        "n": int(len(s)),
        "mediana": float(s.median()),
        "q1": q1,
        "q3": q3,
        "iqr": q3 - q1,
        "min": float(s.min()),
        "max": float(s.max()),
    }


def cronbach_alpha(df_items: pd.DataFrame) -> float | None:
    df_clean = df_items.dropna()
    n_items = df_clean.shape[1]
    n_resp  = df_clean.shape[0]
    if n_resp < 2 or n_items < 2:
        return None
    var_items = df_clean.var(ddof=1).sum()
    var_total = df_clean.sum(axis=1).var(ddof=1)
    if var_total == 0 or pd.isna(var_total):
        return None
    return float((n_items / (n_items - 1)) * (1 - var_items / var_total))


def margem_nominal_pp(n: int, z: float = 1.96, p: float = 0.5) -> float | None:
    if n <= 0:
        return None
    return float(z * math.sqrt(p * (1 - p) / n) * 100)


def holm_correction(p_values: list[float]) -> list[float]:
    """Correção de Holm-Bonferroni para múltiplas comparações."""
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        adj = min(1.0, (m - rank) * p_val)
        running_max = max(running_max, adj)
        adjusted[orig_idx] = running_max
    return adjusted


@st.cache_data
def bootstrap_spearman_ci(x_vals: tuple, y_vals: tuple, n_boot: int = 5000, seed: int = 42):
    """IC 95% para rho de Spearman por bootstrap percentil com 5.000 reamostragens pareadas."""
    x = np.asarray(x_vals, dtype=float)
    y = np.asarray(y_vals, dtype=float)
    n = len(x)
    if n < 3 or np.std(x) == 0 or np.std(y) == 0:
        return None, None
    rng = np.random.default_rng(seed)
    rhos = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        xb, yb = x[idx], y[idx]
        if np.std(xb) == 0 or np.std(yb) == 0:
            continue
        r, _ = stats.spearmanr(xb, yb)
        if not np.isnan(r):
            rhos.append(r)
    if len(rhos) < 100:
        return None, None
    lo, hi = np.percentile(rhos, [2.5, 97.5])
    return float(lo), float(hi)


def fmt_p(p: float | None) -> str:
    if p is None or pd.isna(p):
        return "—"
    if p < 0.001:
        return "< 0,001"
    return f"{p:.4f}".replace(".", ",")


def fmt_num(v: float | None, dec: int = 3) -> str:
    if v is None or pd.isna(v):
        return "—"
    return f"{v:.{dec}f}".replace(".", ",")


# ─── Carregamento e limpeza conforme Seção 5 do Protocolo ─────────────────────
@st.cache_data
def load_and_clean():
    df_raw = pd.read_csv(RAW_FILE)
    total_bruto = len(df_raw)

    descartes = []
    valid_rows = []

    for idx, row in df_raw.iterrows():
        motivo = None

        # 1. Recusa (C0)
        if str(row.get(COL_C0, "")).strip() != "Sim":
            motivo = "1. Recusa de consentimento (C0)"

        # 2. Inelegibilidade (T1-T4)
        elif str(row.get(COL_T1, "")).strip() != "Sim":
            motivo = "2. Inelegível: menor de 18 anos (T1)"
        elif str(row.get(COL_T2, "")).strip() != "Sim":
            motivo = "2. Inelegível: não atua profissionalmente em programação (T2)"
        elif str(row.get(COL_T3, "")).strip() == "Sim":
            motivo = "2. Inelegível: pertence à turma (T3)"
        elif str(row.get(COL_T4, "")).strip() != "Sim":
            motivo = "2. Inelegível: não usou IA no trabalho nos últimos 30 dias (T4)"

        # 3. Campos obrigatórios ausentes ou experiência inválida
        else:
            exp_val = parse_experiencia(pd.Series([row.get(COL_E1, "")])).iloc[0]
            p_vals  = [parse_likert(pd.Series([row.get(c, "")]), LIKERT_CONCORDANCIA_MAP).iloc[0] for c in P_COLS]
            v_vals  = [parse_likert(pd.Series([row.get(c, "")]), LIKERT_FREQUENCIA_MAP).iloc[0] for c in V_COLS]

            if pd.isna(exp_val) or exp_val < 0:
                motivo = "3. Experiência inválida ou ausente (E1)"
            elif any(pd.isna(v) for v in p_vals + v_vals):
                motivo = "3. Campos obrigatórios ausentes (P1–P3 / V1–V3)"
            # 4. Falha em A1 (resposta diferente de 4)
            else:
                a1_val = parse_likert(pd.Series([row.get(COL_A1, "")]), LIKERT_CONCORDANCIA_MAP).iloc[0]
                if a1_val != 4:
                    motivo = "4. Falha na pergunta de atenção (A1 ≠ 4)"

        # 5. Duplicação técnica: formulário sem ID de envio; respostas semelhantes mantidas conforme protocolo.
        if motivo:
            descartes.append({"Registro": idx + 1, "Motivo": motivo})
        else:
            valid_rows.append(row)

    df_valid = pd.DataFrame(valid_rows).reset_index(drop=True)
    df_disc  = pd.DataFrame(descartes)

    # Parse das variáveis analíticas
    df_valid["E1_anos"]   = parse_experiencia(df_valid[COL_E1])
    df_valid["faixa_exp"] = df_valid["E1_anos"].apply(classificar_faixa_exp)

    for col in P_COLS:
        df_valid[col + "_num"] = parse_likert(df_valid[col], LIKERT_CONCORDANCIA_MAP)
    for col in V_COLS:
        df_valid[col + "_num"] = parse_likert(df_valid[col], LIKERT_FREQUENCIA_MAP)

    df_valid["score_produtividade"] = df_valid[[c + "_num" for c in P_COLS]].mean(axis=1)
    df_valid["score_verificacao"]   = df_valid[[c + "_num" for c in V_COLS]].mean(axis=1)
    df_valid["respondeu_Q1"]        = df_valid[COL_Q1].fillna("").astype(str).str.strip().ne("")

    q1_prefix_map = [
        ("Já utilizei IA para revisar um trabalho", ["Revisão"]),
        ("Debugar meus programas", ["Testes"]),
        ("Sugestões relacionadas ao front", ["Outras (apoio geral / restrição)"]),
        ("Com assistentes de IA como Codex", ["Economia de tempo", "Testes", "Retrabalho / ajustes"]),
        ("No dia a dia do trabalho, contudo", ["Outras (apoio geral / restrição)"]),
        ("A ia estava conectada ao meu ambiente", ["Outras (apoio geral / restrição)"]),
        ("Agilizar uma tarefa repetitiva", ["Economia de tempo"]),
        ("Script para enviar 2 Terá", ["Outras (apoio geral / restrição)"]),
        ("ela já terminou uma atividade que passei", ["Revisão", "Retrabalho / ajustes"]),
        ("recebi respostas da IA que pareciam", ["Revisão", "Retrabalho / ajustes"]),
        ("IA achou erros no meu codigo", ["Economia de tempo", "Revisão"]),
        ("Organizar melhor os textos", ["Outras (apoio geral / restrição)"]),
        ("Antes de enviar o material, decidi checar", ["Revisão", "Verificação de requisitos"]),
        ("Durante a implementação de uma nova funcional", ["Economia de tempo", "Revisão", "Testes", "Retrabalho / ajustes"]),
        ("A IA decidiu sozinha a deleção", ["Revisão", "Verificação de requisitos"]),
        ("Correções de bugs críticos", ["Economia de tempo"]),
        ("Me ajudou bastante a desenvolver", ["Economia de tempo"]),
        ("Uso e a verificação de uma sugestão", ["Revisão", "Verificação de requisitos"]),
        ("Ao revisar uma solução sugerida por IA", ["Economia de tempo", "Revisão", "Retrabalho / ajustes"]),
        ("Durante a criação de uma integração", ["Testes", "Retrabalho / ajustes", "Verificação de requisitos"]),
        ("Ao revisar uma sugestão de código da IA", ["Revisão", "Retrabalho / ajustes"]),
        ("Aceitei uma sugestão de IA para agilizar", ["Economia de tempo", "Revisão", "Retrabalho / ajustes"]),
        ("Durante o desenvolvimento de um projeto acadêmico", ["Economia de tempo", "Revisão", "Verificação de requisitos", "Retrabalho / ajustes"]),
        ("Utilizo o Claude Code diariamente", ["Revisão", "Verificação de requisitos"]),
        ("realização de uma atividade profissional", ["Economia de tempo", "Verificação de requisitos"]),
        ("Utilizei a IA para ajudar a identificar erros", ["Economia de tempo", "Revisão"]),
        ("Usei a IA para encontrar possíveis soluções", ["Economia de tempo", "Revisão"]),
    ]

    def codificar_q1(texto):
        t = "" if pd.isna(texto) else str(texto).strip()
        if not t:
            return []
        for prefix, cats in q1_prefix_map:
            if t.startswith(prefix):
                return cats
        return ["Outras (apoio geral / restrição)"]

    df_valid["categorias_Q1"] = df_valid[COL_Q1].apply(codificar_q1)

    return df_raw, df_valid, df_disc, total_bruto


df_raw, df_all, df_disc, total_bruto = load_and_clean()
n_total_valid = len(df_all)

# ─── Barra lateral — Filtros descritivos ──────────────────────────────────────
st.sidebar.title("Filtros por Segmento")
st.sidebar.caption(
    "Conforme o protocolo, os filtros por experiência têm **uso descritivo** "
    "(Perfil, Likert e Confiabilidade). A análise principal das RQs usa a amostra válida completa."
)

sel_faixas = st.sidebar.multiselect(
    "Faixa de experiência (protocolo)",
    options=FAIXAS_EXP,
    default=FAIXAS_EXP,
)

max_exp = float(df_all["E1_anos"].max()) if n_total_valid > 0 else 15.0
exp_range = st.sidebar.slider(
    "Experiência exata (anos)",
    min_value=0.0,
    max_value=max_exp,
    value=(0.0, max_exp),
    step=0.5,
)

st.sidebar.markdown("---")
st.sidebar.markdown("**Fonte:** leitura direta do CSV bruto coletado.")
st.sidebar.markdown(f"**Amostra válida total:** {n_total_valid} / {total_bruto}")

df_desc = df_all[
    (df_all["faixa_exp"].isin(sel_faixas))
    & (df_all["E1_anos"].between(exp_range[0], exp_range[1], inclusive="both"))
].copy()

n_desc = len(df_desc)
me_total = margem_nominal_pp(n_total_valid)
me_desc  = margem_nominal_pp(n_desc)

# ─── Navegação principal ──────────────────────────────────────────────────────
abas = st.tabs([
    "👥 Perfil da Amostra",
    "📊 Itens Likert",
    "🔬 Questões de Pesquisa (RQ1 e RQ2)",
    "🧮 Confiabilidade e Aberta (Q1)",
    "📋 Metodologia e Desvios",
    "📄 Dados Brutos",
])

# ══════════════════════════════════════════════════════════════════════════════
# ABA 1 — PERFIL DA AMOSTRA
# ══════════════════════════════════════════════════════════════════════════════
with abas[0]:
    st.title("👥 Perfil da Amostra")
    st.caption(
        f"Leitura direta de `{RAW_FILE.name}` · Amostra válida completa: {n_total_valid} · "
        f"Segmento filtrado: {n_desc}"
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total recebido (bruto)", total_bruto)
    c2.metric("Descartados", len(df_disc), delta=f"-{len(df_disc)}", delta_color="inverse")
    c3.metric("Válidos (amostra completa)", n_total_valid)
    c4.metric("Margem nominal (95%, p=0,5)", f"±{fmt_num(me_total, 1)} pp")

    st.divider()

    # Descartes por motivo (sem expor horários individuais, conforme LGPD do protocolo)
    st.subheader("Limpeza e Motivos de Descarte")
    st.caption(
        "Ordem de exclusão do protocolo: (1) Recusa → (2) Inelegibilidade → "
        "(3) Campos obrigatórios/E1 inválido → (4) Falha em A1 → (5) Duplicação técnica. "
        "Horários individuais são omitidos conforme seção Ética e LGPD."
    )

    if df_disc.empty:
        st.info("Nenhuma resposta descartada.")
    else:
        contagem_disc = (
            df_disc["Motivo"]
            .value_counts()
            .reset_index()
        )
        contagem_disc.columns = ["Motivo do descarte", "Quantidade"]
        contagem_disc["% do total bruto"] = (
            contagem_disc["Quantidade"] / total_bruto * 100
        ).round(1)

        col_d1, col_d2 = st.columns([1.2, 1])
        with col_d1:
            fig_disc = px.bar(
                contagem_disc.sort_values("Quantidade"),
                x="Quantidade",
                y="Motivo do descarte",
                orientation="h",
                text="Quantidade",
                color="Quantidade",
                color_continuous_scale="Reds",
                title="Descartes por motivo (ordem do protocolo)",
            )
            fig_disc.update_traces(textposition="outside")
            fig_disc.update_layout(
                showlegend=False,
                coloraxis_showscale=False,
                yaxis_title="",
                height=340,
            )
            st.plotly_chart(fig_disc, width="stretch")

        with col_d2:
            st.dataframe(contagem_disc, width="stretch", hide_index=True)

    st.divider()

    # Resumo por mediana e IQR (protocolo Seção 5)
    st.subheader(f"Resumo Descritivo: Mediana e Intervalo Interquartil (n = {n_desc})")
    res_e1   = resumo_mediana_iqr(df_desc["E1_anos"])
    res_prod = resumo_mediana_iqr(df_desc["score_produtividade"])
    res_ver  = resumo_mediana_iqr(df_desc["score_verificacao"])

    tabela_resumo = pd.DataFrame([
        {
            "Variável": "Experiência profissional (E1, anos)",
            "n": res_e1["n"],
            "Mediana": fmt_num(res_e1["mediana"], 2),
            "Q1–Q3": f"{fmt_num(res_e1['q1'], 2)} – {fmt_num(res_e1['q3'], 2)}",
            "IQR": fmt_num(res_e1["iqr"], 2),
            "Mín – Máx": f"{fmt_num(res_e1['min'], 1)} – {fmt_num(res_e1['max'], 1)}",
        },
        {
            "Variável": "Produtividade percebida (média P1–P3)",
            "n": res_prod["n"],
            "Mediana": fmt_num(res_prod["mediana"], 2),
            "Q1–Q3": f"{fmt_num(res_prod['q1'], 2)} – {fmt_num(res_prod['q3'], 2)}",
            "IQR": fmt_num(res_prod["iqr"], 2),
            "Mín – Máx": f"{fmt_num(res_prod['min'], 2)} – {fmt_num(res_prod['max'], 2)}",
        },
        {
            "Variável": "Práticas de verificação (média V1–V3)",
            "n": res_ver["n"],
            "Mediana": fmt_num(res_ver["mediana"], 2),
            "Q1–Q3": f"{fmt_num(res_ver['q1'], 2)} – {fmt_num(res_ver['q3'], 2)}",
            "IQR": fmt_num(res_ver["iqr"], 2),
            "Mín – Máx": f"{fmt_num(res_ver['min'], 2)} – {fmt_num(res_ver['max'], 2)}",
        },
    ])
    st.dataframe(tabela_resumo, width="stretch", hide_index=True)

    st.divider()

    # Distribuição por faixa de experiência e volume diário
    st.subheader("Distribuição por Faixa de Experiência e Coleta Diária")
    col_e1, col_e2 = st.columns(2)

    faixa_counts = (
        df_desc["faixa_exp"]
        .value_counts()
        .reindex(FAIXAS_EXP, fill_value=0)
        .reset_index()
    )
    faixa_counts.columns = ["Faixa", "Respondentes"]
    faixa_counts["%"] = (
        (faixa_counts["Respondentes"] / max(n_desc, 1) * 100).round(1)
    )

    with col_e1:
        fig_faixa = px.bar(
            faixa_counts,
            x="Faixa",
            y="Respondentes",
            text=faixa_counts.apply(lambda r: f"{r['Respondentes']} ({r['%']}%)", axis=1),
            color="Faixa",
            color_discrete_sequence=px.colors.qualitative.Safe,
            title="Respondentes por faixa de experiência (<2, 2 a <5, ≥5 anos)",
        )
        fig_faixa.update_traces(textposition="outside")
        fig_faixa.update_layout(showlegend=False, xaxis_title="", height=360)
        st.plotly_chart(fig_faixa, width="stretch")

    with col_e2:
        # Agregado por dia (sem horários individuais)
        df_dias = df_raw.copy()
        dt = pd.to_datetime(
            df_dias[COL_TIMESTAMP].astype(str).str.replace(" GMT-3", "", regex=False),
            format="%Y/%m/%d %I:%M:%S %p",
            errors="coerce",
        )
        df_dias["dia"] = dt.dt.date
        coleta_dia = df_dias.groupby("dia").size().reset_index(name="Respostas")
        coleta_dia["Acumulado"] = coleta_dia["Respostas"].cumsum()

        fig_dia = go.Figure()
        fig_dia.add_bar(x=coleta_dia["dia"], y=coleta_dia["Respostas"], name="Por dia", marker_color="#91bfdb")
        fig_dia.add_scatter(
            x=coleta_dia["dia"],
            y=coleta_dia["Acumulado"],
            name="Acumulado",
            line=dict(color="#d73027", width=2),
            yaxis="y2",
        )
        fig_dia.update_layout(
            title="Volume diário de respostas recebidas (agregado por data)",
            yaxis=dict(title="Respostas no dia"),
            yaxis2=dict(title="Acumulado", overlaying="y", side="right"),
            legend=dict(orientation="h"),
            height=360,
        )
        st.plotly_chart(fig_dia, width="stretch")


# ══════════════════════════════════════════════════════════════════════════════
# ABA 2 — ITENS LIKERT (BARRAS DIVERGENTES)
# ══════════════════════════════════════════════════════════════════════════════
with abas[1]:
    st.title("📊 Itens em Escala Likert (Barras Divergentes)")
    st.caption(f"Segmento ativo: n = {n_desc} respondentes · Margem nominal: ±{fmt_num(me_desc, 1)} pp" if me_desc else "")

    def plot_likert_divergente(
        df_sub: pd.DataFrame,
        cols: list[str],
        labels: list[str],
        scale: list[str],
        title: str,
        left_label: str,
        right_label: str,
    ):
        rows = []
        for col, lbl in zip(cols, labels):
            vc = df_sub[col].value_counts() if col in df_sub.columns else pd.Series(dtype=int)
            tot = int(vc.sum()) if vc.sum() > 0 else 1
            entry = {"item": lbl}
            for s in scale:
                entry[s] = vc.get(s, 0) / tot * 100
            rows.append(entry)

        df_pct = pd.DataFrame(rows).set_index("item")
        neg_1, neg_2 = scale[0], scale[1]
        mid = scale[2]
        pos_4, pos_5 = scale[3], scale[4]

        def pct_text(vals, min_show=6.0):
            return [f"{v:.0f}%" if v >= min_show else "" for v in vals]

        fig = go.Figure()

        # Lado esquerdo do 0 (empilhado do centro para fora: metade neutro -> 2 -> 1)
        # Assim, da esquerda para a direita, a leitura é sempre 1 | 2 | 3 | 4 | 5
        fig.add_bar(
            y=df_pct.index.tolist(),
            x=[-v / 2 for v in df_pct[mid]],
            name=mid,
            legendgroup=mid,
            legendrank=3,
            orientation="h",
            marker_color=DIVERGENT_COLORS[2],
            showlegend=False,
            text=pct_text(df_pct[mid].values, min_show=12.0),
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color="#222"),
            customdata=df_pct[mid].values,
            hovertemplate=f"%{{y}}<br>{mid}: %{{customdata:.1f}}%<extra></extra>",
        )
        fig.add_bar(
            y=df_pct.index.tolist(),
            x=[-v for v in df_pct[neg_2]],
            name=neg_2,
            legendrank=2,
            orientation="h",
            marker_color=DIVERGENT_COLORS[1],
            text=pct_text(df_pct[neg_2].values),
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color="#222"),
            customdata=df_pct[neg_2].values,
            hovertemplate=f"%{{y}}<br>{neg_2}: %{{customdata:.1f}}%<extra></extra>",
        )
        fig.add_bar(
            y=df_pct.index.tolist(),
            x=[-v for v in df_pct[neg_1]],
            name=neg_1,
            legendrank=1,
            orientation="h",
            marker_color=DIVERGENT_COLORS[0],
            text=pct_text(df_pct[neg_1].values),
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color="white"),
            customdata=df_pct[neg_1].values,
            hovertemplate=f"%{{y}}<br>{neg_1}: %{{customdata:.1f}}%<extra></extra>",
        )

        # Lado direito do 0 (empilhado do centro para fora: metade neutro -> 4 -> 5)
        fig.add_bar(
            y=df_pct.index.tolist(),
            x=[v / 2 for v in df_pct[mid]],
            name=mid,
            legendgroup=mid,
            legendrank=3,
            orientation="h",
            marker_color=DIVERGENT_COLORS[2],
            customdata=df_pct[mid].values,
            hovertemplate=f"%{{y}}<br>{mid}: %{{customdata:.1f}}%<extra></extra>",
        )
        fig.add_bar(
            y=df_pct.index.tolist(),
            x=df_pct[pos_4],
            name=pos_4,
            legendrank=4,
            orientation="h",
            marker_color=DIVERGENT_COLORS[3],
            text=pct_text(df_pct[pos_4].values),
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color="#222"),
            customdata=df_pct[pos_4].values,
            hovertemplate=f"%{{y}}<br>{pos_4}: %{{customdata:.1f}}%<extra></extra>",
        )
        fig.add_bar(
            y=df_pct.index.tolist(),
            x=df_pct[pos_5],
            name=pos_5,
            legendrank=5,
            orientation="h",
            marker_color=DIVERGENT_COLORS[4],
            text=pct_text(df_pct[pos_5].values),
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color="white"),
            customdata=df_pct[pos_5].values,
            hovertemplate=f"%{{y}}<br>{pos_5}: %{{customdata:.1f}}%<extra></extra>",
        )

        # Linha vertical no centro (0%)
        fig.add_vline(x=0, line_width=2, line_color="#444")

        fig.update_layout(
            barmode="relative",
            title=title,
            xaxis=dict(
                title=f"← {left_label}   |   Neutro   |   {right_label} →",
                range=[-105, 105],
                tickvals=[-100, -75, -50, -25, 0, 25, 50, 75, 100],
                ticktext=["100%", "75%", "50%", "25%", "0%", "25%", "50%", "75%", "100%"],
                zeroline=False,
            ),
            yaxis=dict(title="", autorange="reversed"),
            legend=dict(orientation="h", yanchor="bottom", y=1.04, traceorder="normal"),
            height=340,
        )
        return fig

    if n_desc == 0:
        st.warning("Nenhum respondente no filtro selecionado.")
    else:
        st.subheader("Produtividade Percebida (P1–P3 · Concordância)")
        st.caption(f"**P1:** {COL_P1}  \n**P2:** {COL_P2}  \n**P3:** {COL_P3}")
        st.plotly_chart(
            plot_likert_divergente(
                df_desc, P_COLS, P_LABELS, LIKERT_CONCORDANCIA_ORD,
                "Itens P1–P3 (alinhados no ponto neutro)",
                "Discordo (1–2)", "Concordo (4–5)",
            ),
            width="stretch",
        )

        st.divider()

        st.subheader("Práticas de Verificação (V1–V3 · Frequência)")
        st.caption(f"**V1:** {COL_V1}  \n**V2:** {COL_V2}  \n**V3:** {COL_V3}")
        st.plotly_chart(
            plot_likert_divergente(
                df_desc, V_COLS, V_LABELS, LIKERT_FREQUENCIA_ORD,
                "Itens V1–V3 (alinhados no ponto neutro)",
                "Nunca / Raramente (1–2)", "Frequentemente / Sempre (4–5)",
            ),
            width="stretch",
        )

        st.divider()

        st.subheader("Escores Compostos por Faixa de Experiência (Uso Descritivo)")
        st.caption(
            "Cada ponto representa um respondente (média de P1–P3 à esquerda e de V1–V3 à direita, de 1 a 5). "
            "A linha central indica a mediana do grupo e a caixa mostra os 50% centrais das respostas (Q1 a Q3)."
        )
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            fig_bp = px.box(
                df_desc,
                x="faixa_exp",
                y="score_produtividade",
                category_orders={"faixa_exp": FAIXAS_EXP},
                color="faixa_exp",
                color_discrete_sequence=px.colors.qualitative.Safe,
                points="all",
                title="Média P1–P3 por faixa de experiência",
                labels={"faixa_exp": "Faixa", "score_produtividade": "Média P1–P3 (1–5)"},
            )
            fig_bp.update_layout(showlegend=False, height=360)
            st.plotly_chart(fig_bp, width="stretch")

        with col_b2:
            fig_bv = px.box(
                df_desc,
                x="faixa_exp",
                y="score_verificacao",
                category_orders={"faixa_exp": FAIXAS_EXP},
                color="faixa_exp",
                color_discrete_sequence=px.colors.qualitative.Safe,
                points="all",
                title="Média V1–V3 por faixa de experiência",
                labels={"faixa_exp": "Faixa", "score_verificacao": "Média V1–V3 (1–5)"},
            )
            fig_bv.update_layout(showlegend=False, height=360)
            st.plotly_chart(fig_bv, width="stretch")


# ══════════════════════════════════════════════════════════════════════════════
# ABA 3 — QUESTÕES DE PESQUISA (RQ1 E RQ2)
# ══════════════════════════════════════════════════════════════════════════════
with abas[2]:
    st.title("🔬 Questões de Pesquisa (Análise Principal Pré-Registrada)")
    st.info(
        f"Conforme o protocolo (Seção 5): a análise principal usa a **amostra válida completa (n = {n_total_valid})**, "
        "com teste bilateral de **Spearman** (α = 0,05), **correção de Holm** para os dois testes, "
        "**IC 95% por bootstrap percentil (5.000 reamostragens pareadas)** e **margem nominal conservadora (p = 0,5)**."
    )

    # Cálculos principais sobre df_all
    df_rq1 = df_all[["E1_anos", "score_produtividade"]].dropna()
    df_rq2 = df_all[["E1_anos", "score_verificacao"]].dropna()

    rho_1, p_raw_1 = stats.spearmanr(df_rq1["E1_anos"], df_rq1["score_produtividade"])
    rho_2, p_raw_2 = stats.spearmanr(df_rq2["E1_anos"], df_rq2["score_verificacao"])

    p_adj_1, p_adj_2 = holm_correction([float(p_raw_1), float(p_raw_2)])

    ci_1_lo, ci_1_hi = bootstrap_spearman_ci(tuple(df_rq1["E1_anos"]), tuple(df_rq1["score_produtividade"]))
    ci_2_lo, ci_2_hi = bootstrap_spearman_ci(tuple(df_rq2["E1_anos"]), tuple(df_rq2["score_verificacao"]))

    n_1 = len(df_rq1)
    n_2 = len(df_rq2)
    me_1 = margem_nominal_pp(n_1)
    me_2 = margem_nominal_pp(n_2)

    prop_prod_ge4 = float((df_rq1["score_produtividade"] >= 4).mean() * 100)
    prop_ver_ge4  = float((df_rq2["score_verificacao"] >= 4).mean() * 100)

    # ── RQ1 ───────────────────────────────────────────────────────────────────
    st.subheader("RQ1 · Tempo de experiência × Produtividade percebida")
    st.markdown(
        "*Qual é a associação entre o tempo de experiência profissional e a produtividade percebida "
        "ao usar assistentes de IA para programação?*"
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("ρ de Spearman (efeito)", fmt_num(rho_1, 3))
    k2.metric("p-valor bruto", fmt_p(float(p_raw_1)))
    k3.metric("p-valor Holm", fmt_p(p_adj_1))
    k4.metric("IC 95% (bootstrap 5k)", f"[{fmt_num(ci_1_lo, 3)}; {fmt_num(ci_1_hi, 3)}]")
    k5.metric("Média P1–P3 ≥ 4", f"{fmt_num(prop_prod_ge4, 1)}% (±{fmt_num(me_1, 1)} pp)")

    sig_1 = "estatisticamente significativa após correção de Holm (p_adj < 0,05)" if p_adj_1 < 0.05 else "**não** estatisticamente significativa após correção de Holm (p_adj ≥ 0,05)"
    st.markdown(
        f"**Conclusão técnica (n = {n_1}):** Associação positiva {sig_1} "
        f"(ρ = {fmt_num(rho_1, 3)}, p bruto = {fmt_p(float(p_raw_1))}, p Holm = {fmt_p(p_adj_1)}). "
        f"**{fmt_num(prop_prod_ge4, 1)}%** (denominador = {n_1}, margem nominal = ±{fmt_num(me_1, 1)} pp) "
        "apresentaram média de produtividade percebida ≥ 4."
    )
    st.markdown(
        f"**Em resumo:** A grande maioria dos participantes (**{fmt_num(prop_prod_ge4, 1)}%**) "
        "percebe ganho de produtividade com assistentes de IA, independentemente do tempo de carreira. "
        "Ainda assim, há uma tendência **leve a moderada** (ρ = 0,308) de profissionais com mais anos de experiência "
        "relatarem ganhos ligeiramente maiores do que iniciantes, embora o intervalo de confiança amplo indique que "
        "esse efeito varia bastante de pessoa para pessoa."
    )

    fig_rq1 = px.scatter(
        df_rq1,
        x="E1_anos",
        y="score_produtividade",
        trendline="ols",
        labels={"E1_anos": "Experiência profissional E1 (anos)", "score_produtividade": "Produtividade percebida (média P1–P3)"},
        title=f"RQ1 · E1 × Média P1–P3 (n = {n_1}, ρ = {fmt_num(rho_1, 3)})",
        color_discrete_sequence=["#4575b4"],
    )
    fig_rq1.update_traces(line=dict(width=4), selector=dict(mode="lines"))
    fig_rq1.update_layout(height=360)
    st.plotly_chart(fig_rq1, width="stretch")

    st.divider()

    # ── RQ2 ───────────────────────────────────────────────────────────────────
    st.subheader("RQ2 · Tempo de experiência × Práticas de verificação")
    st.markdown(
        "*Qual é a associação entre o tempo de experiência profissional e a frequência de práticas "
        "de verificação das sugestões de código geradas por assistentes de IA?*"
    )

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("ρ de Spearman (efeito)", fmt_num(rho_2, 3))
    m2.metric("p-valor bruto", fmt_p(float(p_raw_2)))
    m3.metric("p-valor Holm", fmt_p(p_adj_2))
    m4.metric("IC 95% (bootstrap 5k)", f"[{fmt_num(ci_2_lo, 3)}; {fmt_num(ci_2_hi, 3)}]")
    m5.metric("Média V1–V3 ≥ 4", f"{fmt_num(prop_ver_ge4, 1)}% (±{fmt_num(me_2, 1)} pp)")

    sig_2 = "estatisticamente significativa após correção de Holm (p_adj < 0,05)" if p_adj_2 < 0.05 else "**não** estatisticamente significativa após correção de Holm (p_adj ≥ 0,05)"
    st.markdown(
        f"**Conclusão técnica (n = {n_2}):** Associação positiva {sig_2} "
        f"(ρ = {fmt_num(rho_2, 3)}, p bruto = {fmt_p(float(p_raw_2))}, p Holm = {fmt_p(p_adj_2)}). "
        f"**{fmt_num(prop_ver_ge4, 1)}%** (denominador = {n_2}, margem nominal = ±{fmt_num(me_2, 1)} pp) "
        "apresentaram média de práticas de verificação ≥ 4."
    )
    st.markdown(
        f"**Em resumo:** Cerca de **{fmt_num(prop_ver_ge4, 1)}%** dos respondentes afirmam "
        "revisar, testar ou checar requisitos com frequência (média ≥ 4) antes de aceitar o código da IA. "
        "Além disso, profissionais mais experientes tendem a verificar as sugestões **um pouco mais** do que os menos "
        "experientes (correlação fraca, ρ = 0,281), mas como o intervalo de confiança chega bem perto de zero, "
        "essa diferença prática é pequena."
    )

    fig_rq2 = px.scatter(
        df_rq2,
        x="E1_anos",
        y="score_verificacao",
        trendline="ols",
        labels={"E1_anos": "Experiência profissional E1 (anos)", "score_verificacao": "Práticas de verificação (média V1–V3)"},
        title=f"RQ2 · E1 × Média V1–V3 (n = {n_2}, ρ = {fmt_num(rho_2, 3)})",
        color_discrete_sequence=["#d73027"],
    )
    fig_rq2.update_traces(line=dict(width=4), selector=dict(mode="lines"))
    fig_rq2.update_layout(height=360)
    st.plotly_chart(fig_rq2, width="stretch")

    # Resumo comparativo dos dois testes
    st.divider()
    st.subheader("Tabela-Síntese dos Testes Principais (Holm)")
    st.dataframe(
        pd.DataFrame([
            {
                "RQ": "RQ1 (Produtividade)",
                "Teste": "Spearman bilateral",
                "n": n_1,
                "ρ (tamanho de efeito)": fmt_num(rho_1, 3),
                "IC 95% bootstrap": f"[{fmt_num(ci_1_lo, 3)}; {fmt_num(ci_1_hi, 3)}]",
                "p-valor bruto": fmt_p(float(p_raw_1)),
                "p-valor Holm": fmt_p(p_adj_1),
                "Proporção ≥ 4": f"{fmt_num(prop_prod_ge4, 1)}% (±{fmt_num(me_1, 1)} pp)",
            },
            {
                "RQ": "RQ2 (Verificação)",
                "Teste": "Spearman bilateral",
                "n": n_2,
                "ρ (tamanho de efeito)": fmt_num(rho_2, 3),
                "IC 95% bootstrap": f"[{fmt_num(ci_2_lo, 3)}; {fmt_num(ci_2_hi, 3)}]",
                "p-valor bruto": fmt_p(float(p_raw_2)),
                "p-valor Holm": fmt_p(p_adj_2),
                "Proporção ≥ 4": f"{fmt_num(prop_ver_ge4, 1)}% (±{fmt_num(me_2, 1)} pp)",
            },
        ]),
        width="stretch",
        hide_index=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# ABA 4 — CONFIABILIDADE E RESPOSTA ABERTA (Q1)
# ══════════════════════════════════════════════════════════════════════════════
with abas[3]:
    st.title("🧮 Confiabilidade dos Construtos e Resposta Aberta (Q1)")
    st.caption(
        f"Calculado sobre o segmento filtrado (n = {n_desc}). "
        "O Alfa de Cronbach mede se as 3 perguntas de cada bloco são consistentes entre si (valores ≥ 0,70 são aceitáveis para juntá-las em uma média). "
        "Os mapas de calor mostram a correlação de Spearman entre cada par de perguntas: valores positivos (azuis) indicam que os itens caminham na mesma direção."
    )

    df_p_items = df_desc[[c + "_num" for c in P_COLS]].rename(columns={c + "_num": l for c, l in zip(P_COLS, P_LABELS)})
    df_v_items = df_desc[[c + "_num" for c in V_COLS]].rename(columns={c + "_num": l for c, l in zip(V_COLS, V_LABELS)})

    alpha_p = cronbach_alpha(df_p_items)
    alpha_v = cronbach_alpha(df_v_items)

    def interpretar_alpha(a: float | None) -> str:
        if a is None:
            return "Indisponível (variabilidade insuficiente)"
        if a >= 0.8:
            return "Bom (≥ 0,80)"
        if a >= 0.7:
            return "Aceitável (≥ 0,70)"
        return "Abaixo de 0,70 (interpretar com cautela conforme protocolo)"

    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.subheader("Produtividade Percebida (P1–P3)")
        st.metric("Alfa de Cronbach", fmt_num(alpha_p, 3))
        st.caption(f"Classificação: {interpretar_alpha(alpha_p)}")
        if len(df_p_items.dropna()) >= 2:
            corr_p = df_p_items.corr(method="spearman")
            fig_cp = px.imshow(
                corr_p, text_auto=".2f", color_continuous_scale="RdBu", zmin=-1, zmax=1,
                title="Correlação inter-item (Spearman): P1–P3",
            )
            fig_cp.update_layout(height=300)
            st.plotly_chart(fig_cp, width="stretch")

    with col_c2:
        st.subheader("Práticas de Verificação (V1–V3)")
        st.metric("Alfa de Cronbach", fmt_num(alpha_v, 3))
        st.caption(f"Classificação: {interpretar_alpha(alpha_v)}")
        if len(df_v_items.dropna()) >= 2:
            corr_v = df_v_items.corr(method="spearman")
            fig_cv = px.imshow(
                corr_v, text_auto=".2f", color_continuous_scale="RdBu", zmin=-1, zmax=1,
                title="Correlação inter-item (Spearman): V1–V3",
            )
            fig_cv.update_layout(height=300)
            st.plotly_chart(fig_cv, width="stretch")

    st.divider()

    # Resposta aberta Q1 (agregada, sem expor textos individuais na apresentação conforme LGPD)
    st.subheader("Pergunta Aberta (Q1): Contagem e Categorias Previstas")
    st.caption(f"**Q1:** {COL_Q1}")
    n_q1_resp = int(df_desc["respondeu_Q1"].sum())
    n_q1_vazio = n_desc - n_q1_resp

    q1a, q1b, q1c = st.columns(3)
    q1a.metric("Respondentes no segmento", n_desc)
    q1b.metric("Responderam Q1 (opcional)", n_q1_resp)
    q1c.metric("Taxa de preenchimento Q1", f"{(n_q1_resp / max(n_desc, 1) * 100):.1f}%")

    # Contagem dinâmica por categoria sobre as respostas abertas do segmento filtrado
    todas_cats = [
        "Revisão",
        "Economia de tempo",
        "Retrabalho / ajustes",
        "Verificação de requisitos",
        "Testes",
        "Outras (apoio geral / restrição)",
    ]
    contagem_cats = {c: 0 for c in todas_cats}
    for cats in df_desc["categorias_Q1"]:
        for c in cats:
            contagem_cats[c] = contagem_cats.get(c, 0) + 1

    denom_q1 = max(n_q1_resp, 1)
    q1_categorias_df = pd.DataFrame([
        {
            "Categoria": c,
            "Menções": contagem_cats[c],
            f"% dos que responderam Q1 (n={n_q1_resp})": round(contagem_cats[c] / denom_q1 * 100, 1) if n_q1_resp > 0 else 0.0,
        }
        for c in todas_cats
    ])

    col_q1_g, col_q1_t = st.columns([1.2, 1])
    with col_q1_g:
        fig_q1 = px.bar(
            q1_categorias_df.sort_values("Menções"),
            x="Menções",
            y="Categoria",
            orientation="h",
            text="Menções",
            color="Menções",
            color_continuous_scale="Blues",
            title=f"Menções por categoria na pergunta aberta Q1 (n = {n_q1_resp})",
        )
        fig_q1.update_traces(textposition="outside")
        fig_q1.update_layout(showlegend=False, coloraxis_showscale=False, yaxis_title="", height=320)
        st.plotly_chart(fig_q1, width="stretch")

    with col_q1_t:
        st.dataframe(q1_categorias_df, width="stretch", hide_index=True)
        st.caption(
            "Obs.: A soma dos percentuais ultrapassa 100% porque uma mesma resposta pode citar mais de uma categoria."
        )

    st.info(
        "Por diretriz de **Ética e LGPD do protocolo (Seção 6)**, textos livres individuais e horários não são exibidos "
        "na apresentação. Uma mesma resposta pode receber mais de uma categoria (Seção 5)."
    )


# ══════════════════════════════════════════════════════════════════════════════
# ABA 5 — METODOLOGIA E DESVIOS
# ══════════════════════════════════════════════════════════════════════════════
with abas[4]:
    st.title("📋 Metodologia e Desvios em Relação ao Protocolo (Parte 1)")

    st.subheader("1. Objetivo GQM e Questões de Pesquisa (Protocolo Pré-Registrado)")
    st.markdown("""
- **Objetivo GQM:** **Analisar** o uso de assistentes de IA generativa em tarefas profissionais de programação
  **com o propósito de** investigar a associação do tempo de experiência com a produtividade percebida e a
  frequência de práticas de verificação das sugestões, **do ponto de vista de** profissionais de desenvolvimento
  de software, **no contexto de** pessoas que atuam no Brasil e usaram esses assistentes no trabalho nos últimos 30 dias.
- **RQ1:** Qual é a associação entre o tempo de experiência profissional e a produtividade percebida ao usar assistentes de IA para programação?
- **RQ2:** Qual é a associação entre o tempo de experiência profissional e a frequência de práticas de verificação das sugestões de código geradas por assistentes de IA?
    """)

    st.divider()

    st.subheader("2. Desvios e Comparação Planejado × Executado")
    desvios_df = pd.DataFrame([
        {
            "Aspecto do Protocolo": "Tamanho da amostra",
            "Planejado (Parte 1)": "Meta de 100 respostas válidas (±9,8 pp); mínimo de 50 (±13,9 pp).",
            "Executado (Parte 2)": f"{n_total_valid} respostas válidas (±{fmt_num(me_total, 1)} pp) de {total_bruto} recebidas.",
            "Justificativa / Impacto": "Mínimo de 50 atingido dentro do prazo (encerramento em 22/11/2026); meta de 100 não alcançada, resultando em margem nominal maior (±13,3 pp).",
        },
        {
            "Aspecto do Protocolo": "Envios duplicados (etapa 5 de limpeza)",
            "Planejado (Parte 1)": "Descartar cópias se houver comprovante técnico de envio repetido (ex.: mesmo ID de submissão); sem prova, manter.",
            "Executado (Parte 2)": "Formulário sem login/e-mail por LGPD; o CSV do Google Forms não traz ID de submissão.",
            "Justificativa / Impacto": "Seguindo o próprio protocolo, nenhuma resposta foi descartada por duplicidade.",
        },
        {
            "Aspecto do Protocolo": "Período de coleta e pré-teste",
            "Planejado (Parte 1)": "Pré-teste em 12/11 (5 respostas fora da amostra); coleta de 13 a 22/11/2026.",
            "Executado (Parte 2)": "Coleta registrada de 13/11/2026 a 22/11/2026 sem alteração de datas.",
            "Justificativa / Impacto": "Sem desvio de calendário.",
        },
        {
            "Aspecto do Protocolo": "Codificação da pergunta aberta (Q1)",
            "Planejado (Parte 1)": "Codificação independente por 2 integrantes nas 5 categorias iniciais + consenso.",
            "Executado (Parte 2)": f"Classificação das {int(df_all['respondeu_Q1'].sum())} respostas nas 5 categorias iniciais + 'Outras'; textos omitidos na tela por LGPD.",
            "Justificativa / Impacto": "Contagem exibida na aba Confiabilidade e Aberta (Q1), permitindo múltiplos códigos por resposta.",
        },
    ])
    st.dataframe(desvios_df, width="stretch", hide_index=True)

    st.divider()

    st.subheader("3. Ameaças à Validade (Seção 7 do Protocolo)")
    ameacas_df = pd.DataFrame([
        {"Ameaça": "Não resposta e autosseleção", "Mitigação": "Convite neutro, diversificação de canais/horários e relato do perfil alcançado."},
        {"Ameaça": "Desejabilidade social e memória", "Mitigação": "Formulário sem identificação solicitada, sem avaliação individual e referência aos últimos 30 dias."},
        {"Ameaça": "Validade dos construtos", "Mitigação": "Pré-teste realizado, produtividade declarada como percebida, alfa de Cronbach reportado e experiência/verificação analisadas separadamente."},
        {"Ameaça": "Confundimento e validade externa", "Mitigação": "Interpretação restrita à amostra de conveniência e usuários recentes no Brasil; tarefas/ferramentas/políticas não controladas."},
    ])
    st.dataframe(ameacas_df, width="stretch", hide_index=True)

    st.divider()

    st.subheader("4. Questionário e Rastreabilidade (Seção 3 do Protocolo)")
    questionario_df = pd.DataFrame([
        {"Item": "C0", "Pergunta": COL_C0, "RQ e métrica": "RQ1 e RQ2 · consentimento", "Escala": "Nominal · Sim / Não"},
        {"Item": "T1", "Pergunta": COL_T1, "RQ e métrica": "RQ1 e RQ2 · maioridade", "Escala": "Nominal · Sim / Não"},
        {"Item": "T2", "Pergunta": COL_T2, "RQ e métrica": "RQ1 e RQ2 · atuação elegível", "Escala": "Nominal · Sim / Não"},
        {"Item": "T3", "Pergunta": COL_T3, "RQ e métrica": "RQ1 e RQ2 · vínculo com a turma", "Escala": "Nominal · Sim / Não"},
        {"Item": "T4", "Pergunta": COL_T4, "RQ e métrica": "RQ1 e RQ2 · uso recente", "Escala": "Nominal · Sim / Não"},
        {"Item": "E1", "Pergunta": COL_E1, "RQ e métrica": "RQ1 e RQ2 · tempo de experiência", "Escala": "Razão · número ≥ 0"},
        {"Item": "P1", "Pergunta": COL_P1, "RQ e métrica": "RQ1 · tempo percebido", "Escala": "Ordinal · concordância 1 a 5"},
        {"Item": "P2", "Pergunta": COL_P2, "RQ e métrica": "RQ1 · volume percebido", "Escala": "Ordinal · concordância 1 a 5"},
        {"Item": "P3", "Pergunta": COL_P3, "RQ e métrica": "RQ1 · esforço percebido", "Escala": "Ordinal · concordância 1 a 5"},
        {"Item": "V1", "Pergunta": COL_V1, "RQ e métrica": "RQ2 · revisão do código", "Escala": "Ordinal · frequência 1 a 5"},
        {"Item": "V2", "Pergunta": COL_V2, "RQ e métrica": "RQ2 · teste do código", "Escala": "Ordinal · frequência 1 a 5"},
        {"Item": "V3", "Pergunta": COL_V3, "RQ e métrica": "RQ2 · checagem de requisitos", "Escala": "Ordinal · frequência 1 a 5"},
        {"Item": "A1", "Pergunta": COL_A1, "RQ e métrica": "RQ1 e RQ2 · atenção", "Escala": "Ordinal · concordância 1 a 5"},
        {"Item": "Q1", "Pergunta": COL_Q1, "RQ e métrica": "RQ1 e RQ2 · categorias e menções", "Escala": "Texto opcional · categorias nominais"},
    ])
    st.dataframe(questionario_df, width="stretch", hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# ABA 6 — DADOS BRUTOS (CSV)
# ══════════════════════════════════════════════════════════════════════════════
with abas[5]:
    st.title("📄 Dados Brutos do CSV")
    st.caption(
        f"Arquivo: `{RAW_FILE.name}` · {len(df_raw)} registros · {len(df_raw.columns)} colunas"
    )
    st.dataframe(df_raw, width="stretch", height=600)
