import io
from datetime import date, datetime

import pandas as pd
import streamlit as st
import altair as alt
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="G&V - Volumes (Toras, Cavaco & Lenha)", layout="wide")

# ----------------------------- Helpers -----------------------------
MESES = ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]
UNITS_BY_TIPO = {"Toras": ["ST"], "Cavaco": ["TN", "m3"], "Lenha": ["ST", "m3", "TN"]}
COLS = ["Data","Tipo","Cliente","Unidade","Quantidade","Status"]

def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")

# ----------------------------- Seed -----------------------------
SEED_ROWS = [
    ["2025-07-25","Toras","Eucamad","ST",3531.49,"ok"],
    ["2025-07-25","Toras","GVP","ST",6118.91,"ok"],
    ["2025-07-25","Toras","Cezan","ST",2547.84,"ok"],
    ["2025-07-25","Toras","Italac","ST",1776.22,"ok"],
    ["2025-07-25","Toras","Cal Oeste","ST",2639.89,"ok"],
    ["2025-07-25","Toras","Plumatex","ST",1212.31,"ok"],
    ["2025-07-25","Toras","Machado","ST",1662.96,"ok"],
    ["2025-07-25","Toras","Miguel e Miguel","ST",140.99,"ok"],
    ["2025-07-25","Toras","Ripack","ST",292.33,"ok"],
    ["2025-07-25","Cavaco","Cereal","TN",5768.16,"ok"],
    ["2025-07-25","Cavaco","Cargill","TN",759.13,"verificando"],
    ["2025-07-25","Cavaco","Bunge Rondonópolis","TN",1377.55,"verificando"],
    ["2025-07-25","Cavaco","Agra","m3",897.23,"ok"],
    ["2025-07-25","Cavaco","McCain","TN",445.14,"ok"],
    ["2025-07-25","Cavaco","Bunge L.","TN",764.57,"ok"],
    ["2025-07-25","Cavaco","Itambé","TN",98.16,"ok"],
    ["2025-07-25","Cavaco","Ebba","TN",276.12,"ok"],
    ["2025-07-25","Cavaco","Goiás Rendereng","TN",34.12,"ok"],
    ["2025-07-25","Lenha","Cliente Lenha (exemplo)","ST",500,"ok"],
]

# Inicializa o DataFrame em sessão
if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(SEED_ROWS, columns=COLS)
    st.session_state.df["Data"] = pd.to_datetime(st.session_state.df["Data"]).dt.date
    st.session_state.df["Cliente"] = st.session_state.df["Cliente"].astype(str)
    st.session_state.df["Tipo"] = st.session_state.df["Tipo"].astype(str)
    st.session_state.df["Unidade"] = st.session_state.df["Unidade"].astype(str)
    st.session_state.df["Status"] = st.session_state.df["Status"].astype(str)
    st.session_state.df["Quantidade"] = pd.to_numeric(st.session_state.df["Quantidade"], errors="coerce").fillna(0.0)

df = st.session_state.df

# ----------------------------- Sidebar -----------------------------
st.sidebar.title("⚙️ Controles")
tipo_sel = st.sidebar.selectbox("Tipo", ["Todos", "Toras", "Cavaco", "Lenha"], index=0)
ano_sel = st.sidebar.number_input("Ano", min_value=2024, max_value=2100, value=2025, step=1)
mes_idx = st.sidebar.selectbox("Mês", list(range(1,13)), index=6, format_func=lambda i: f"{MESES[i-1]} ({i:02d})")

# Lista de clientes robusta (sem NaN e normalizada como string)
clientes_series = df["Cliente"] if "Cliente" in df.columns else pd.Series([], dtype=str)
clientes_all = clientes_series.dropna().astype(str).unique().tolist()
clientes_all = sorted(clientes_all, key=lambda s: s.lower())

cliente_sel = st.sidebar.selectbox("Cliente", ["Todos"] + clientes_all, index=0)

st.sidebar.markdown("---")
st.sidebar.subheader("CSV")
st.sidebar.caption("A exportação principal fica no bloco da tabela.")

# ----------------------------- Título -----------------------------
st.title("📊 Cavaco, Toras & Lenha — Volume Diário (G&V)")

# ----------------------------- Filtros no DataFrame -----------------------------
df_use = df.copy()
df_use["Data"] = pd.to_datetime(df_use["Data"]).dt.date
df_use = df_use[(pd.to_datetime(df_use["Data"]).dt.year == ano_sel) &
                (pd.to_datetime(df_use["Data"]).dt.month == mes_idx)]
if tipo_sel != "Todos":
    df_use = df_use[df_use["Tipo"] == tipo_sel]
if cliente_sel != "Todos":
    df_use = df_use[df_use["Cliente"] == cliente_sel]

# ----------------------------- Gráficos (Altair) -----------------------------
left, right = st.columns(2)

with left:
    st.subheader("📈 Acumulado do período (mês selecionado)")
    if df_use.empty:
        st.info("Nenhum registro encontrado com os filtros selecionados.")
    else:
        df_sorted = df_use.sort_values("Data").copy()
        df_sorted["Acumulado"] = df_sorted["Quantidade"].cumsum()
        line = alt.Chart(df_sorted).mark_line(point=True).encode(
            x=alt.X("Data:T", title="Data"),
            y=alt.Y("Acumulado:Q", title="Quantidade acumulada"),
            tooltip=COLS + ["Acumulado"]
        )
        st.altair_chart(line, use_container_width=True)

with right:
    st.subheader("🏆 Ranking por Cliente (mês selecionado)")
    if df_use.empty:
        st.info("Nenhum registro para ranking.")
        bar_data = pd.DataFrame(columns=["Cliente","Quantidade"])
    else:
        bar_data = df_use.groupby("Cliente", as_index=False)["Quantidade"].sum().sort_values("Quantidade", ascending=False)
        bar_chart = alt.Chart(bar_data).mark_bar().encode(
            x=alt.X("Cliente:N", sort="-y"),
            y=alt.Y("Quantidade:Q"),
            tooltip=["Cliente","Quantidade"]
        )
        st.altair_chart(bar_chart, use_container_width=True)

# ----------------------------- CRUD: Lançamentos -----------------------------
st.subheader("📋 Lançamentos do período filtrado")

colA, colB = st.columns([3,1])
with colA:
    st.caption("Edite os valores diretamente na tabela abaixo. As mudanças são salvas em sessão.")
with colB:
    csv_data = csv_bytes(df_use[COLS]) if not df_use.empty else b""
    st.download_button("⬇️ Exportar CSV (filtrado)", data=csv_data, file_name=f"gv_volumes_{ano_sel}-{mes_idx:02d}.csv", mime="text/csv", disabled=df_use.empty)

edited_df = st.data_editor(
    df_use[COLS],
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Data": st.column_config.DateColumn("Data", format="YYYY-MM-DD"),
        "Tipo": st.column_config.SelectboxColumn("Tipo", options=["Toras","Cavaco","Lenha"]),
        "Unidade": st.column_config.SelectboxColumn("Unidade", options=["ST","TN","m3"]),
        "Status": st.column_config.SelectboxColumn("Status", options=["ok","verificando"]),
        "Quantidade": st.column_config.NumberColumn("Quantidade", step=0.01, min_value=0.0),
    },
    key="editor_filtered",
)

def apply_back_to_global(original_global: pd.DataFrame, filtered_edited: pd.DataFrame) -> pd.DataFrame:
    mask_period = (
        (pd.to_datetime(original_global["Data"]).dt.year == ano_sel) &
        (pd.to_datetime(original_global["Data"]).dt.month == mes_idx)
    )
    if tipo_sel != "Todos":
        mask_period &= (original_global["Tipo"] == tipo_sel)
    if cliente_sel != "Todos":
        mask_period &= (original_global["Cliente"] == cliente_sel)
    remaining = original_global.loc[~mask_period].copy()
    merged = pd.concat([remaining, filtered_edited[COLS]], ignore_index=True)
    return merged

if st.button("💾 Salvar alterações do período filtrado"):
    st.session_state.df = apply_back_to_global(st.session_state.df, edited_df[COLS])
    st.success("Alterações salvas no app (sessão atual).")
    st.rerun()

# ----------------------------- Adicionar novo lançamento -----------------------------
with st.expander("➕ Adicionar novo lançamento"):
    c1, c2, c3 = st.columns(3)
    with c1:
        nova_data = st.date_input("Data", value=date.today())
        novo_tipo = st.selectbox("Tipo do produto", ["Toras","Cavaco","Lenha"], index=0, key="novo_tipo")
    with c2:
        unidades = UNITS_BY_TIPO[novo_tipo]
        nova_unidade = st.selectbox("Unidade", unidades, index=0, key="nova_unidade")
        nova_qtd = st.number_input("Quantidade", min_value=0.0, step=0.01, key="nova_qtd")
    with c3:
        novo_cliente = st.text_input("Cliente", key="novo_cliente")
        novo_status = st.selectbox("Status", ["ok","verificando"], index=0, key="novo_status")

    if st.button("Salvar novo lançamento"):
        if novo_cliente.strip() == "":
            st.warning("Informe o nome do cliente.")
        else:
            new_row = {
                "Data": nova_data.strftime("%Y-%m-%d"),
                "Tipo": novo_tipo,
                "Cliente": novo_cliente.strip(),
                "Unidade": nova_unidade,
                "Quantidade": float(nova_qtd),
                "Status": novo_status
            }
            st.session_state.df.loc[len(st.session_state.df)] = new_row
            st.success("Registro adicionado!")
            st.rerun()

# ----------------------------- Importar CSV -----------------------------
st.subheader("📥 Importar CSV")
st.caption("Formato esperado: Data,Tipo,Cliente,Unidade,Quantidade,Status")
file = st.file_uploader("Selecione um arquivo CSV", type=["csv"])
if file is not None:
    try:
        new = pd.read_csv(file)
        new = new[[c for c in COLS if c in new.columns]].copy()
        for c in COLS:
            if c not in new.columns:
                if c == "Quantidade":
                    new[c] = 0.0
                elif c == "Data":
                    new[c] = date.today().strftime("%Y-%m-%d")
                elif c == "Status":
                    new[c] = "ok"
                else:
                    new[c] = ""
        new["Data"] = pd.to_datetime(new["Data"]).dt.date
        new["Quantidade"] = pd.to_numeric(new["Quantidade"], errors="coerce").fillna(0.0)
        new["Status"] = new["Status"].astype(str).str.lower().where(
            new["Status"].astype(str).str.lower().isin(["ok","verificando"]), "ok"
        )

        st.session_state.df = pd.concat([st.session_state.df, new[COLS]], ignore_index=True)
        st.success(f"Importado {len(new)} linha(s)!")
        st.rerun()
    except Exception as e:
        st.error(f"Falha ao importar: {e}")

# ----------------------------- Exportar IMAGEM (Pillow) -----------------------------
st.markdown("---")
st.subheader("🖼️ Exportar imagem do quadro de clientes (ranking)")

def build_share_image_pillow(bar_df: pd.DataFrame, title: str) -> bytes:
    # Preparar dados
    if bar_df.empty:
        bar_df = pd.DataFrame({"Cliente": ["—"], "Quantidade": [0]})
    bar_df = bar_df.sort_values("Quantidade", ascending=False).reset_index(drop=True)

    # Canvas
    W, H = 1200, 800
    margin = 40
    bg = (250, 250, 252)
    card = (255, 255, 255)
    text = (17, 24, 39)
    muted = (100, 116, 139)
    bar_color = (16, 185, 129)

    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    # Fonts (fallback para default do Pillow)
    try:
        font_title = ImageFont.truetype("arial.ttf", 36)
        font_sub = ImageFont.truetype("arial.ttf", 20)
        font_row = ImageFont.truetype("arial.ttf", 18)
    except:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()
        font_row = ImageFont.load_default()

    # Card area
    card_x0, card_y0 = margin, margin
    card_x1, card_y1 = W - margin, H - margin
    draw.rounded_rectangle([(card_x0, card_y0), (card_x1, card_y1)], radius=20, fill=card)

    # Title
    draw.text((card_x0 + 24, card_y0 + 18), title, font=font_title, fill=text)
    # Subheader
    sub = "Ranking de clientes (tabela + barras)"
    draw.text((card_x0 + 24, card_y0 + 64), sub, font=font_sub, fill=muted)

    # Table + Bars region
    top = card_y0 + 110
    left = card_x0 + 24
    right = card_x1 - 24
    line_h = 28
    max_rows = min(18, len(bar_df))  # limita para caber bem
    usable_h = (card_y1 - 24) - top
    if max_rows * line_h > usable_h:
        line_h = max(22, usable_h // max_rows)

    # colunas
    col_cliente = left
    col_qtd = left + 560
    bar_left = left + 680
    bar_right = right
    bar_max_w = bar_right - bar_left

    # header row
    draw.text((col_cliente, top), "Cliente", font=font_sub, fill=muted)
    draw.text((col_qtd,     top), "Quantidade", font=font_sub, fill=muted)
    y = top + 32

    max_q = float(bar_df["Quantidade"].max()) if len(bar_df) else 1.0

    for i in range(max_rows):
        row = bar_df.iloc[i]
        cliente = str(row["Cliente"])
        qtd = float(row["Quantidade"])
        draw.text((col_cliente, y), cliente, font=font_row, fill=text)
        draw.text((col_qtd, y), f"{qtd:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), font=font_row, fill=text)

        # bar
        w = 0 if max_q <= 0 else int(bar_max_w * (qtd / max_q))
        bar_y0 = y + 4
        bar_y1 = y + line_h - 6
        draw.rounded_rectangle([(bar_left, bar_y0), (bar_left + w, bar_y1)], radius=8, fill=(16,185,129))

        y += line_h

    # Render to bytes
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

rank_df = pd.DataFrame(columns=["Cliente","Quantidade"])
if not df_use.empty:
    rank_df = df_use.groupby("Cliente", as_index=False)["Quantidade"].sum()

rank_title = f"G&V • Ranking por Cliente — {MESES[mes_idx-1].upper()}/{ano_sel}"
png_bytes = build_share_image_pillow(rank_df, rank_title)

st.download_button(
    "⬇️ Exportar imagem (PNG) do ranking",
    data=png_bytes,
    file_name=f"gv_ranking_{ano_sel}-{mes_idx:02d}.png",
    mime="image/png",
    disabled=df_use.empty
)

# ----------------------------- Rodapé -----------------------------
st.markdown("---")
st.caption("POC • G&V • Dados em sessão do Streamlit. Para persistência real (Google Sheets/Firestore) e agendamento de envios automáticos por e-mail/WhatsApp, posso integrar quando quiser.")
