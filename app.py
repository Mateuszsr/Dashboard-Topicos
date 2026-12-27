from pathlib import Path
import sqlite3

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
st.markdown("""
<style>
.block-container {padding-top: 4rem; padding-inline: 3vw}
[data-testid="stMetricValue"] {font-size: clamp(16px, 1.5vw, 26px)}
[data-testid="stMetricValue"] > div {white-space: normal; overflow-wrap: anywhere}
</style>""", unsafe_allow_html=True)
st.title("Vendas no varejo gamer")
st.caption("Estudo acadêmico com dados simulados · Mateus Ramos e Antonio Gabriel")
st.markdown("[Como os dados foram tratados e as métricas foram escolhidas ↗](https://github.com/Mateuszsr/Dashboard-Topicos/blob/main/DECISOES.md)")
with st.expander(f"Qualidade dos dados · Pedidos excluídos ({len(falhas)})"):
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
        escolha = st.multiselect(titulo, sorted(base[campo].unique()), placeholder="Todas as opções", key="f_" + campo)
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
for coluna, (nome, valor) in zip(st.columns([1.65, 1, 1, 1, 1.5]), metricas):
    coluna.metric(nome, valor)
if parcial:
    st.caption("Valor por pedido considera apenas os itens selecionados nos pedidos que os incluem.")

cat = resumo(dados, "categoria")
lider = cat.index[0]
volume = cat.Unidades.idxmax()
st.info(f"**{lider}** responde por **{br(cat.iloc[0]['Participação (%)'], 1)}%** da receita. "
        f"Em volume, **{volume}** lidera com **{br(cat.loc[volume, 'Unidades'])}** unidades.")

tendencia, ranking, retencao, segmentos, detalhe = st.tabs(["Evolução", "Categorias e produtos", "Retenção", "Segmentos RFM", "Exportação"])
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
    meses = pd.period_range(*periodo, freq="M")
    completos = meses[(meses.start_time.date >= periodo[0]) & (meses.end_time.date <= periodo[1])]
    mensal = dados.groupby(dados.data_pedido.dt.to_period("M")).preco_parcial.sum().reindex(completos, fill_value=0)
    crescimento = (mensal / mensal.shift().replace(0, float("nan")) - 1) * 100
    st.subheader("Crescimento mensal da receita")
    if crescimento.count():
        variacoes = crescimento.dropna()
        exibir(px.bar(x=variacoes.index.astype(str), y=variacoes.values,
                      color_discrete_sequence=[VERDE], labels={"x": "Mês", "y": "Variação (%)"}).update_yaxes(ticksuffix="%"))
    else:
        st.info("Selecione dois meses completos consecutivos com receita no mês anterior.")
    st.caption("Comparação com o mês anterior. Meses parciais e variações sem base positiva ficam fora do gráfico.")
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


with retencao:
    st.subheader("Quem voltou a comprar?")
    st.caption("Cada grupo começa na primeira compra observada dentro dos filtros. M1 é o mês seguinte. Meses parciais e futuros ficam em branco.")
    atividade = dados[["id_cliente", "data_pedido"]].copy()
    atividade["mes"] = atividade.data_pedido.dt.to_period("M")
    atividade["grupo"] = atividade.groupby("id_cliente").mes.transform("min")
    atividade["idade"] = atividade.mes.astype(int) - atividade.grupo.astype(int)
    contagem = atividade.groupby(["grupo", "idade"]).id_cliente.nunique().unstack()
    taxas = contagem.reindex(columns=range(13)).fillna(0).div(contagem[0], axis=0) * 100
    taxas = taxas.loc[taxas.index.isin(completos)].copy()
    for i in taxas:
        taxas.loc[~(taxas.index + i).isin(completos), i] = float("nan")
    if taxas.empty:
        st.info("Amplie o período para incluir grupos de meses completos.")
    else:
        taxas.index = [f"{g} · {int(contagem.loc[g, 0])} clientes" for g in taxas.index]
        taxas.columns = [f"M{i}" for i in taxas]
        mapa = px.imshow(taxas, aspect="auto", text_auto=".0f", color_continuous_scale="Blues",
                         labels={"color": "%", "x": "Meses desde a primeira compra", "y": "Grupo"})
        mapa.update_layout(height=max(300, 30 * len(taxas) + 130))
        st.plotly_chart(mapa, use_container_width=True)
        st.caption("Percentual do grupo que comprou em cada mês. Um retorno pode ocorrer após uma pausa. Valores arredondados.")
        st.download_button("Baixar retenção (%)", taxas.round(2).to_csv(sep=";", decimal=",").encode("utf-8-sig"), "retencao.csv")

with segmentos:
    st.subheader("Recência, frequência e valor")
    banco = sqlite3.connect(":memory:")
    try:
        dados[["id_cliente", "id_pedido", "data_pedido", "preco_parcial"]].to_sql("itens", banco, index=False)
        sql = arquivo.with_name("clientes.sql").read_text(encoding="utf-8-sig")
        clientes = pd.read_sql_query(sql, banco, params={"fim": periodo[1].isoformat()})
    finally:
        banco.close()
    recorrentes = clientes.pedidos.gt(1)
    st.metric("Clientes com dois ou mais pedidos", br(100 * recorrentes.mean(), 1) + "%",
              help="Percentual de clientes com mais de um pedido distinto no recorte.")
    grupos = clientes.groupby("segmento").agg(
        Clientes=("id_cliente", "size"), Dias=("dias", "median"),
        Pedidos=("pedidos", "mean"), Receita=("valor", "sum")).sort_values("Receita", ascending=False)
    grupos.index.name = "Segmento"
    st.dataframe(grupos.round(2), use_container_width=True)
    st.caption("Dias desde a última compra até o fim do filtro (mediana), pedidos por cliente (média) e receita total em reais.")
    st.markdown("**Como interpretar** · Compra única tem prioridade. Entre os demais, os 33% menos recentes são candidatos à reativação. Destaques estão no terço superior das três medidas. Alto valor reúne os demais do terço superior em gasto. O restante aparece em Recorrentes. Empates compartilham a posição superior. Os cortes mudam com os filtros.")
    st.download_button("Baixar segmentos", grupos.round(2).to_csv(sep=";", decimal=",").encode("utf-8-sig"), "rfm.csv")
