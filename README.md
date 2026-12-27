# Vendas no varejo gamer

[**Abrir o dashboard interativo ↗**](https://dashboard-topicos-whveanvztaev75yijvuz6b.streamlit.app/) · [**Como as decisões foram tomadas**](DECISOES.md) · Dados simulados

**Em quanto tempo os clientes voltam?** Na série completa, 97,7% compraram mais de uma vez. Com 30 dias de acompanhamento, 24,5% fizeram o segundo pedido nesse prazo. O [estudo de caso](DECISOES.md) explica os denominadores, a exclusão de um pedido inconsistente e os limites da segmentação RFM.

**Gadgets lidera em receita, enquanto Hardware vende mais unidades.** Entre 02/01/2018 e 15/03/2020, Gadgets faturou R$ 68,98 milhões com 41.846 unidades. Hardware vendeu 535 unidades a mais e faturou R$ 54,53 milhões. A diferença aparece no valor médio por unidade, cerca de R$ 1.648 contra R$ 1.287.

![Receita e unidades das cinco principais categorias](categorias.png)

## Decisão comercial

Para planejar reposição, eu investigaria primeiro o giro dos produtos de Hardware. Para avaliar a exposição da receita, acompanharia Gadgets e Hardware em conjunto. As duas categorias concentram 51,2% das vendas em reais. Antes de definir descontos, seria preciso conhecer custos e margens.

## Indicadores da base simulada

| Receita | Pedidos distintos | Clientes distintos | Unidades | Ticket médio |
|---:|---:|---:|---:|---:|
| R$ 241.033.857 | 16.134 | 2.997 | 265.666 | R$ 14.939,50 |

Cada linha representa um item de pedido. A receita soma `preco_parcial`. Somar `total_pedido` repetiria o valor para cada item. O ticket divide receita por pedidos distintos. Ao filtrar produtos ou categorias, o numerador inclui só os itens selecionados.

Das 88.583 linhas originais, seis pertencem ao pedido 16135. Seus subtotais conhecidos somam R$ 9.817 frente a R$ 16.827 declarados. Mesmo estimando o item ausente em 2 × R$ 1.200, restam R$ 4.610 sem explicação. O painel exclui o pedido inteiro antes dos filtros e preserva o [CSV original](base_dashboard.csv).

## Como explorar

No painel, compare receita e unidades na aba de categorias. Use os filtros laterais para investigar produtos por UF e exporte a tabela agregada. A série termina em março parcial de 2020. Para comparar anos completos, ajuste as datas para períodos equivalentes.

## Execução local

Com Python 3.13 e Git instalados, execute em um ambiente virtual.

```bash
git clone https://github.com/Mateuszsr/Dashboard-Topicos.git
cd Dashboard-Topicos
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

O [aplicativo](app.py) lê o arquivo local com pandas e apresenta gráficos interativos com Plotly e Streamlit.

Projeto acadêmico de **Mateus Ramos e Antonio Gabriel**, com dados simulados.

## Comportamento dos clientes

Na base completa, 97,7% dos clientes fizeram pelo menos dois pedidos. Essa proporção depende da duração da janela e não mede retorno mensal.

- **Retenção** · Cada linha acompanha os clientes pela primeira compra observada no recorte. M1 mede a parcela que comprou no mês seguinte. O mapa cobre até M12, omite meses parciais e deixa em branco o futuro. Um cliente antigo pode parecer novo quando o início do período muda.
- **Crescimento** · A variação da receita compara meses completos consecutivos. Meses sem vendas recebem zero. A variação fica indefinida se o mês anterior teve receita zero.
- **RFM** · A [consulta SQLite](clientes.sql) usa dias desde a última compra, pedidos distintos e gasto acumulado. A função CUME_DIST preserva empates. Os cortes de 33% e 67% são exploratórios. A segmentação orienta hipóteses para campanhas e não estima a probabilidade de abandono.

Para executar os testes de indicadores, filtros e reconciliação, use `python test_dashboard.py`.
