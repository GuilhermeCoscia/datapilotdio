import os
import json
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
st.set_page_config(page_title="Data Pilot", layout="wide")


@st.cache_data
def load_data():
    df = pd.read_csv("sales_clean.csv", sep=";", decimal=",", encoding="utf-8")
    df["data"] = pd.to_datetime(df["data"])
    if "nome_completo" not in df.columns:
        df["nome_completo"] = (
            df["nome_cliente"].astype(str).str.strip()
            + " "
            + df["sobrenome_cliente"].astype(str).str.strip()
        )
    return df


df = load_data()


def filtrar_concluidos(dados, categoria=None, produto=None, data_inicio=None, data_fim=None):
    mask = dados["status"] == "concluido"
    if categoria and categoria != "Todas":
        mask &= dados["categoria"].str.lower() == categoria.lower()
    if produto and produto != "Todos":
        mask &= dados["produto"].str.lower() == produto.lower()
    if data_inicio:
        mask &= dados["data"] >= pd.to_datetime(data_inicio)
    if data_fim:
        mask &= dados["data"] <= pd.to_datetime(data_fim)
    return dados[mask].copy()


def get_receita_total(categoria=None, produto=None, data_inicio=None, data_fim=None):
    return {
        "receita_total": round(float(filtrar_concluidos(df, categoria, produto, data_inicio, data_fim)["receita"].sum()), 2),
        "categoria": categoria or "Todas",
        "produto": produto or "Todos",
    }


def get_total_pedidos(categoria=None, produto=None, data_inicio=None, data_fim=None):
    return {
        "total_pedidos": int(len(filtrar_concluidos(df, categoria, produto, data_inicio, data_fim))),
        "categoria": categoria or "Todas",
        "produto": produto or "Todos",
    }


def get_ticket_medio(categoria=None, produto=None, data_inicio=None, data_fim=None):
    c = filtrar_concluidos(df, categoria, produto, data_inicio, data_fim)
    return {
        "ticket_medio": round(float(c["receita"].mean()) if len(c) else 0.0, 2),
        "categoria": categoria or "Todas",
        "produto": produto or "Todos",
    }


def get_clientes_unicos(categoria=None, produto=None):
    c = filtrar_concluidos(df, categoria, produto)
    return {"clientes_unicos": int(c["nome_completo"].nunique()), "categoria": categoria or "Todas", "produto": produto or "Todos"}


def get_taxa_cancelamento(categoria=None, produto=None):
    base = df.copy()
    if categoria and categoria != "Todas":
        base = base[base["categoria"].str.lower() == categoria.lower()]
    if produto and produto != "Todos":
        base = base[base["produto"].str.lower() == produto.lower()]
    total = len(base)
    canc = int((base["status"] == "cancelado").sum())
    return {"taxa_cancelamento_percentual": round((canc / total * 100) if total else 0.0, 2), "cancelados": canc, "total_pedidos_base": total}


def get_receita_media_por_cliente(categoria=None, produto=None):
    c = filtrar_concluidos(df, categoria, produto)
    n = c["nome_completo"].nunique()
    return {"receita_media_por_cliente": round(float(c["receita"].sum() / n) if n else 0.0, 2), "clientes_unicos": int(n)}


def get_top_cidades(limite=5, categoria=None, produto=None):
    r = filtrar_concluidos(df, categoria, produto).groupby("cidade", as_index=False)["receita"].sum().sort_values("receita", ascending=False).head(int(limite))
    r["receita"] = r["receita"].round(2)
    return {"top_cidades": r.to_dict(orient="records")}


def get_top_produtos(limite=5, categoria=None):
    r = filtrar_concluidos(df, categoria).groupby("produto", as_index=False).agg(receita=("receita", "sum"), quantidade=("quantidade", "sum")).sort_values("receita", ascending=False).head(int(limite))
    r["receita"] = r["receita"].round(2)
    return {"top_produtos": r.to_dict(orient="records")}


def get_metricas_por_mes(categoria=None, produto=None):
    base = df.copy()
    if categoria and categoria != "Todas":
        base = base[base["categoria"].str.lower() == categoria.lower()]
    if produto and produto != "Todos":
        base = base[base["produto"].str.lower() == produto.lower()]
    concluidos = base[base["status"] == "concluido"]
    mensal = concluidos.groupby("mes", as_index=False).agg(receita=("receita", "sum"), total_pedidos=("pedido_id", "count"), ticket_medio=("receita", "mean"), clientes_unicos=("nome_completo", "nunique"))
    mensal["receita_media_por_cliente"] = mensal["receita"] / mensal["clientes_unicos"]
    canc = base.groupby("mes", as_index=False).agg(total_base=("pedido_id", "count"), cancelados=("status", lambda s: (s == "cancelado").sum()))
    canc["taxa_cancelamento_percentual"] = (canc["cancelados"] / canc["total_base"] * 100).fillna(0.0)
    res = mensal.merge(canc[["mes", "taxa_cancelamento_percentual"]], on="mes", how="left").sort_values("mes")
    cols = ["receita", "ticket_medio", "receita_media_por_cliente", "taxa_cancelamento_percentual"]
    res[cols] = res[cols].round(2)
    return {"categoria": categoria or "Todas", "produto": produto or "Todos", "metricas_por_mes": res.to_dict(orient="records")}


def get_possiveis_duplicatas():
    base = df.copy()
    base["_data_key"] = pd.to_datetime(base["data"]).dt.strftime("%Y-%m-%d")
    base["_produto_key"] = base["produto"].astype(str).str.strip().str.lower()
    base["_sobrenome_key"] = base["sobrenome_cliente"].astype(str).str.strip().str.lower()
    chaves = ["_data_key", "_produto_key", "_sobrenome_key"]
    dups = base[base.duplicated(subset=chaves, keep=False)].copy()
    grupos = []
    for (data_k, prod_k, sob_k), grp in dups.groupby(chaves):
        itens = [
            {
                "pedido_id": int(row["pedido_id"]),
                "data": str(row["_data_key"]),
                "nome_cliente": str(row["nome_cliente"]),
                "sobrenome_cliente": str(row["sobrenome_cliente"]),
                "produto": str(row["produto"]),
                "categoria": str(row["categoria"]),
                "cidade": str(row["cidade"]),
                "quantidade": int(row["quantidade"]),
                "receita": round(float(row["receita"]), 2),
                "status": str(row["status"]),
            }
            for _, row in grp.sort_values("pedido_id").iterrows()
        ]
        grupos.append({"chave": {"data": data_k, "produto": prod_k, "sobrenome_cliente": sob_k}, "quantidade_registros": len(itens), "vendas": itens})
    return {"total_grupos_duplicados": len(grupos), "grupos_possiveis_duplicatas": grupos}

TOOL_MAP = {
    "get_receita_total": get_receita_total,
    "get_total_pedidos": get_total_pedidos,
    "get_ticket_medio": get_ticket_medio,
    "get_clientes_unicos": get_clientes_unicos,
    "get_taxa_cancelamento": get_taxa_cancelamento,
    "get_receita_media_por_cliente": get_receita_media_por_cliente,
    "get_top_cidades": get_top_cidades,
    "get_top_produtos": get_top_produtos,
    "get_metricas_por_mes": get_metricas_por_mes,
    "get_possiveis_duplicatas": get_possiveis_duplicatas,
}

TOOLS = [
    {"type": "function", "function": {"name": "get_receita_total", "description": "Receita total de pedidos concluídos. Pode filtrar por categoria, produto e datas.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}, "produto": {"type": "string"}, "data_inicio": {"type": "string"}, "data_fim": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_total_pedidos", "description": "Quantidade de pedidos concluídos. Pode filtrar por categoria, produto e datas.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}, "produto": {"type": "string"}, "data_inicio": {"type": "string"}, "data_fim": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_ticket_medio", "description": "Ticket médio dos pedidos concluídos. Pode filtrar por categoria, produto e datas.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}, "produto": {"type": "string"}, "data_inicio": {"type": "string"}, "data_fim": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_clientes_unicos", "description": "Clientes únicos (nome e sobrenome) em pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}, "produto": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_taxa_cancelamento", "description": "Taxa de cancelamento percentual.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}, "produto": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_receita_media_por_cliente", "description": "Receita média por cliente único (nome e sobrenome).", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}, "produto": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_top_cidades", "description": "Top cidades por receita.", "parameters": {"type": "object", "properties": {"limite": {"type": "integer"}, "categoria": {"type": "string"}, "produto": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_top_produtos", "description": "Top produtos mais vendidos por receita e quantidade.", "parameters": {"type": "object", "properties": {"limite": {"type": "integer"}, "categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_metricas_por_mes", "description": "Métricas mês a mês: receita, pedidos, ticket médio, clientes únicos, receita média por cliente e taxa de cancelamento.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}, "produto": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "get_possiveis_duplicatas", "description": "Verifica e retorna em conjuntos (grupos) as compras com possíveis duplicatas: mesma data, mesmo produto e mesmo sobrenome do cliente.", "parameters": {"type": "object", "properties": {}}}},
]

menu = st.sidebar.radio("Navegação", ["Painel de Vendas", "Conversa com os Dados", "Adicionar Vendas"])
st.sidebar.divider()
if st.sidebar.button("🛑 Encerrar aplicação"):
    st.sidebar.warning("Encerrando o servidor...")
    os._exit(0)

if menu == "Painel de Vendas":
    st.title("📊 Data Pilot — Painel de Vendas")
    categorias = ["Todas"] + sorted(df["categoria"].dropna().unique().tolist())
    cat_sel = st.sidebar.selectbox("Filtrar por categoria", categorias)
    base_prod = df if cat_sel == "Todas" else df[df["categoria"] == cat_sel]
    produtos = ["Todos"] + sorted(base_prod["produto"].dropna().unique().tolist())
    prod_sel = st.sidebar.selectbox("Filtrar por produto", produtos)
    concluidos = filtrar_concluidos(df, cat_sel, prod_sel)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Receita Total", f"R$ {concluidos['receita'].sum():,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    c2.metric("Pedidos Concluídos", len(concluidos))
    c3.metric("Ticket Médio", f"R$ {concluidos['receita'].mean() if len(concluidos) else 0:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    c4.metric("Receita Média / Cliente", f"R$ {get_receita_media_por_cliente(cat_sel, prod_sel)['receita_media_por_cliente']:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

    mensal = concluidos.groupby("mes", as_index=False)["receita"].sum().sort_values("mes")
    st.plotly_chart(px.line(mensal, x="mes", y="receita", markers=True, title="Receita por Mês"), use_container_width=True)

    col_g1, col_g2 = st.columns(2)
    with col_g1:
        top5 = pd.DataFrame(get_top_cidades(5, cat_sel, prod_sel)["top_cidades"])
        st.plotly_chart(px.bar(top5, x="cidade", y="receita", title="Top 5 Cidades que Mais Vendem"), use_container_width=True)
    with col_g2:
        top_prod = pd.DataFrame(get_top_produtos(5, cat_sel)["top_produtos"])
        st.plotly_chart(px.bar(top_prod, x="produto", y="receita", title="Top 5 Produtos por Receita"), use_container_width=True)

elif menu == "Conversa com os Dados":
    st.title("💬 Data Pilot — Conversa com os Dados")
    if "history" not in st.session_state:
        st.session_state.history = []
    for m in st.session_state.history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    prompt = st.chat_input("Pergunte sobre suas vendas em português...")
    if prompt:
        st.session_state.history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        api_key = os.getenv("OPENROUTER_API_KEY")
        model = os.getenv("OPENROUTER_MODEL", "openrouter/free")
        if not api_key:
            answer = "⚠️ Configure `OPENROUTER_API_KEY` no arquivo `.env`."
        else:
            client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
            msgs = [{"role": "system", "content": "Você é o Data Pilot. Responda em português usando apenas os números retornados pelas ferramentas."}, {"role": "user", "content": prompt}]
            resp = client.chat.completions.create(model=model, messages=msgs, tools=TOOLS, tool_choice="auto")
            msg = resp.choices[0].message
            if msg.tool_calls:
                msgs.append(msg)
                for call in msg.tool_calls:
                    args = json.loads(call.function.arguments or "{}")
                    res = TOOL_MAP[call.function.name](**args)
                    msgs.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(res, ensure_ascii=False)})
                answer = client.chat.completions.create(model=model, messages=msgs).choices[0].message.content
            else:
                answer = msg.content
        st.session_state.history.append({"role": "assistant", "content": answer})
        with st.chat_message("assistant"):
            st.markdown(answer)

else:
    st.title("➕ Data Pilot — Adicionar Vendas")
    st.write("Cadastre uma nova venda. Ela será salva em `sales_clean.csv` e já aparecerá no painel e no chat.")
    categorias_existentes = sorted(df["categoria"].dropna().unique().tolist())
    cidades_existentes = sorted(df["cidade"].dropna().unique().tolist())
    produtos_existentes = sorted(df["produto"].dropna().unique().tolist())
    proximo_id = int(df["pedido_id"].max()) + 1 if len(df) else 1001
    with st.form("form_nova_venda", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            data_venda = st.date_input("Data da venda", value=pd.Timestamp.today().date())
            nome_cliente = st.text_input("Nome do cliente", placeholder="Ex: Ana")
            sobrenome_cliente = st.text_input("Sobrenome do cliente", placeholder="Ex: Silva")
            categoria = st.selectbox("Categoria", categorias_existentes if categorias_existentes else ["Eletrônicos", "Roupas", "Casa", "Livros", "Esportes"])
            produto = st.text_input("Produto", value=produtos_existentes[0] if produtos_existentes else "Notebook")
        with c2:
            cidade = st.selectbox("Cidade", cidades_existentes if cidades_existentes else ["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Curitiba", "Porto Alegre"])
            quantidade = st.number_input("Quantidade", min_value=1, step=1, value=1)
            preco_unitario = st.number_input("Preço unitário (R$)", min_value=0.01, step=1.0, format="%.2f", value=100.00)
            status = st.selectbox("Status", ["concluido", "cancelado", "pendente"])
            receita_prevista = round(quantidade * preco_unitario, 2)
            st.info(f"Receita prevista: R$ {receita_prevista:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        submitted = st.form_submit_button("Salvar venda")
    if submitted:
        if not nome_cliente.strip() or not sobrenome_cliente.strip() or not produto.strip():
            st.error("Preencha nome do cliente, sobrenome do cliente e produto.")
        else:
            nome_limpo = nome_cliente.strip()
            sobrenome_limpo = sobrenome_cliente.strip()
            nova_linha = pd.DataFrame([{
                "pedido_id": proximo_id,
                "data": pd.to_datetime(data_venda),
                "nome_cliente": nome_limpo,
                "sobrenome_cliente": sobrenome_limpo,
                "nome_completo": f"{nome_limpo} {sobrenome_limpo}",
                "categoria": categoria,
                "produto": produto.strip(),
                "cidade": cidade,
                "quantidade": int(quantidade),
                "preco_unitario": float(preco_unitario),
                "status": status,
                "receita": round(int(quantidade) * float(preco_unitario), 2),
                "mes": pd.to_datetime(data_venda).strftime("%Y-%m"),
            }])
            df_atualizado = pd.concat([df, nova_linha], ignore_index=True)
            df_atualizado.to_csv("sales_clean.csv", sep=";", decimal=",", index=False, encoding="utf-8")
            st.cache_data.clear()
            st.success(f"Venda #{proximo_id} ({produto.strip()} — {nome_limpo} {sobrenome_limpo}) salva com sucesso!")
    st.subheader("Últimas vendas registradas")
    colunas_exibir = ["pedido_id", "data", "nome_cliente", "sobrenome_cliente", "categoria", "produto", "cidade", "quantidade", "preco_unitario", "receita", "status"]
    colunas_presentes = [c for c in colunas_exibir if c in df.columns]
    st.dataframe(df.sort_values("pedido_id", ascending=False)[colunas_presentes].head(10), use_container_width=True)
