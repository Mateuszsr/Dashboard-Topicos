from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Vendas | Varejo gamer", layout="wide")
AZUL, VERDE = "#3156AC", "#008877"


def br(valor, casas=0):
    return f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


@st.cache_data
def carregar(caminho, versao):
    campos = "id_pedido id_cliente data_pedido categoria nome_produto uf sexo quantidade preco_parcial total_pedido metodo_pagamento"
    itens = pd.read_csv(caminho, usecols=campos.split(), parse_dates=["data_pedido"])
    pedidos = itens.groupby("id_pedido").agg(
        soma=("preco_parcial", "sum"), declarado=("total_pedido", "first"),
        completos=("preco_parcial", "count"), linhas=("quantidade", "size"),
        totais=("total_pedido", "nunique"))
    falhas = pedidos[(pedidos.completos != pedidos.linhas) |
                     (pedidos.totais != 1) |
                     ((pedidos.soma - pedidos.declarado).abs() > 0.01)]
    return itens[~itens.id_pedido.isin(falhas.index)], falhas


def resumo(df, chave):
    tabela = df.groupby(chave).agg(
        Receita=("preco_parcial", "sum"), Unidades=("quantidade", "sum"),
        Pedidos=("id_pedido", "nunique"), Clientes=("id_cliente", "nunique"))
    tabela["Participação (%)"] = 100 * tabela.Receita / df.preco_parcial.sum()
    return tabela.sort_values("Receita", ascending=False)


def exibir(fig):
    fig.update_layout(height=330, margin=dict(l=0, r=20, t=15, b=10),
                      separators=",.", xaxis_title=None, yaxis_title=None)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


arquivo = Path(__file__).with_name("base_dashboard.csv")
base, falhas = carregar(arquivo, arquivo.stat().st_mtime_ns)
st.title("Vendas no varejo gamer")
st.caption("Estudo acadêmico com dados simulados · Mateus Ramos e Antonio Gabriel")
with st.expander(f"Qualidade dos dados · {len(falhas)} pedido(s) excluído(s)"):
    st.write("Antes dos filtros, somamos os itens de cada pedido. Excluímos pedidos com subtotal ausente, total inconsistente ou diferença superior a R$ 0,01.")
    st.dataframe(falhas, use_container_width=True)

with st.sidebar:
    st.header("Filtros")
    if st.button("Limpar filtros", use_container_width=True):
        for key in list(st.session_state):
            if key.startswith("f_"):
                del st.session_state[key]
    inicio, fim = base.data_pedido.min().date(), base.data_pedido.max().date()
    periodo = st.date_input("Período", (inicio, fim), min_value=inicio,
                            max_value=fim, format="DD/MM/YYYY", key="f_datas")
    if len(periodo) != 2:
        st.info("Selecione a data inicial e a final.")
        st.stop()
    dados = base[base.data_pedido.between(*map(pd.Timestamp, periodo))]
    for campo, titulo in [("categoria", "Categoria"), ("nome_produto", "Produto"),
                          ("uf", "UF do cliente"), ("metodo_pagamento", "Pagamento"),
                          ("sexo", "Sexo cadastrado")]:
        escolha = st.multiselect(titulo, sorted(base[campo].unique()), key="f_" + campo)
        if escolha:
            dados = dados[dados[campo].isin(escolha)]
    st.caption("Campos vazios incluem todas as opções.")

if dados.empty:
    st.info("Nenhuma venda encontrada. Amplie o período ou limpe os filtros.")
    st.stop()

receita = dados.preco_parcial.sum()
pedidos = dados.id_pedido.nunique()
parcial = bool(st.session_state.f_categoria or st.session_state.f_nome_produto)
metricas = [
    ("Receita", "R$ " + br(receita)), ("Pedidos", br(pedidos)),
    ("Clientes", br(dados.id_cliente.nunique())), ("Unidades", br(dados.quantidade.sum())),
    ("Valor por pedido" if parcial else "Ticket médio", "R$ " + br(receita / pedidos, 2))]
for coluna, (nome, valor) in zip(st.columns(5), metricas):
    coluna.metric(nome, valor)
if parcial:
    st.caption("Valor por pedido considera apenas os itens selecionados nos pedidos que os incluem.")

cat = resumo(dados, "categoria")
lider = cat.index[0]
volume = cat.Unidades.idxmax()
st.info(f"**{lider}** responde por **{br(cat.iloc[0]['Participação (%)'], 1)}%** da receita. "
        f"Em volume, **{volume}** lidera com **{br(cat.loc[volume, 'Unidades'])}** unidades.")

tendencia, ranking, detalhe = st.tabs(["Evolução", "Categorias e produtos", "Regiões e exportação"])
with tendencia:
    a, b = st.columns(2)
    indicador = a.selectbox("Indicador", ["Receita", "Pedidos", "Unidades", "Clientes"])
    passo = b.radio("Agrupar por", ["Mês", "Semana", "Dia"], horizontal=True)
    freq = {"Mês": "M", "Semana": "W-SUN", "Dia": "D"}[passo]
    serie = resumo(dados, dados.data_pedido.dt.to_period(freq)).sort_index()
    serie.index = serie.index.to_timestamp()
    fig = px.line(serie, x=serie.index, y=indicador, color_discrete_sequence=[AZUL])
    fig.update_traces(mode="lines+markers", marker_size=5)
    exibir(fig)
    st.caption("Datas indicam o início de cada intervalo. Somente períodos com vendas aparecem. Os extremos podem cobrir períodos incompletos. Receita em reais.")
with ranking:
    medida = st.radio("Ordenar por", ["Receita", "Unidades"], horizontal=True)
    for coluna, campo, titulo in zip(st.columns(2), ["categoria", "nome_produto"], ["Categorias", "10 principais produtos"]):
        with coluna:
            st.subheader(titulo)
            top = resumo(dados, campo).nlargest(10, medida).sort_values(medida)
            exibir(px.bar(top, x=medida, y=top.index, orientation="h",
                          color_discrete_sequence=[VERDE], text_auto=".3s"))
    st.caption("Receita em reais. A base não informa custos ou margem.")
with detalhe:
    grupo = st.selectbox("Detalhar por", ["UF", "Categoria", "Produto", "Pagamento"])
    chave = {"UF": "uf", "Categoria": "categoria", "Produto": "nome_produto", "Pagamento": "metodo_pagamento"}[grupo]
    tabela = resumo(dados, chave).rename_axis(grupo).round(2)
    st.dataframe(tabela, use_container_width=True)
    st.caption("Um pedido ou cliente pode aparecer em vários grupos. Participação calculada sobre a receita filtrada.")
    st.download_button("Baixar resumo em CSV", tabela.to_csv(sep=";", decimal=",").encode("utf-8-sig"),
                       "vendas.csv", "text/csv")

