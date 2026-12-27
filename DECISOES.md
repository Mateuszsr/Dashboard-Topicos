# Em quanto tempo os clientes voltam a comprar?

[Dashboard interativo](https://dashboard-topicos-whveanvztaev75yijvuz6b.streamlit.app/) · [Resumo do projeto](README.md) · [Reproduzir os cálculos](recompra.py)

Uma equipe de CRM quer decidir quando entrar em contato com quem fez a primeira compra. Se olhar apenas a recorrência histórica, pode concluir que quase todo mundo volta por conta própria. Os dados simulados do varejo gamer permitem investigar o prazo de retorno. Para medir o efeito de uma campanha, precisaríamos de um experimento.

| Pergunta | Clientes | Resultado |
|---|---:|---:|
| Quantos fizeram pelo menos dois pedidos em toda a série? | 2.928 de 2.997 | **97,7%** |
| Quantos fizeram o segundo pedido em até 30 dias, com acompanhamento completo? | 733 de 2.993 | **24,5%** |
| Entre os que começaram em janeiro de 2019, quantos compraram em fevereiro? | 42 de 187 | **22,5%** |

**Decisão proposta** — Usar a recompra em 30 dias como indicador inicial de uma campanha de segunda compra. O prazo é uma hipótese comercial. Antes de escolher o dia do contato, vale examinar o intervalo entre pedidos por categoria. Um consumidor pode precisar de outro jogo bem antes de trocar de monitor.

## 1. O que conta como venda?

O [CSV](base_dashboard.csv) contém 88.583 linhas de itens entre 02/01/2018 e 15/03/2020. Um pedido com três produtos pode ocupar três linhas. O campo `total_pedido` aparece em cada uma delas.

Nos pedidos válidos, somar essa coluna gera **R$ 1.685.270.577**. Somar `preco_parcial` gera **R$ 241.033.857**. Essa diferença de quase sete vezes explica por que a unidade de análise precisa ser definida antes do cálculo.

| Medida | Unidade e regra |
|---|---|
| Receita | Somar os subtotais dos itens selecionados |
| Ticket médio | Dividir a receita por 16.134 pedidos distintos na base completa |
| Recompra | Ordenar pedidos distintos de cada cliente |
| Retenção mensal | Contar cada cliente uma vez por mês, mesmo com vários pedidos |

Com um filtro de produto, o valor por pedido inclui apenas aquele produto. Para medir o valor da cesta completa dos compradores desse produto, seria preciso selecionar os pedidos correspondentes e recuperar todos os seus itens.

## 2. Por que excluir um pedido inteiro?

O [painel](app.py) confere os subtotais antes de aplicar filtros. Procura itens sem subtotal, pedidos sem um único total distinto preenchido e divergências acima de R$ 0,01.

No pedido **16135**, os cinco subtotais preenchidos somavam R$ 9.817. O sexto item tinha duas unidades a R$ 1.200. Mesmo estimando mais R$ 2.400, a soma chegaria a R$ 12.217, ainda R$ 4.610 abaixo dos R$ 16.827 declarados.

Preencher com zero reduziria a receita registrada. Usar a média ignoraria o preço conhecido. A análise exclui as seis linhas desse pedido e preserva o arquivo original. Restam **88.577 itens**. Em uma operação real, a divergência seguiria para conferência com o sistema de origem.

## 3. Por que 97,7% e 24,5% são compatíveis?

Quem voltou depois de um ano conta na recorrência histórica. Para avaliar uma campanha de boas-vindas, interessa saber quem voltou dentro de uma janela comum.

O [cálculo complementar](recompra.py) considera o primeiro pedido observado e procura o segundo, inclusive no mesmo dia. A base termina em 15/03/2020. Quatro clientes começaram após 14/02/2020 e ficaram fora do denominador porque não tinham 30 dias completos de acompanhamento. Isso evita tratar falta de observação como ausência de retorno.

Os 30 dias foram definidos para explorar uma hipótese. A base não informa satisfação, exposição a campanhas ou compras anteriores à série. A taxa histórica, sozinha, não comprova fidelidade.

## 4. Como ler as coortes no painel

Abra **Retenção** sem filtros. Na linha de janeiro de 2019, os 187 clientes formam o denominador fixo.

| Indicador | M0 · Jan | M1 · Fev | M2 · Mar | M3 · Abr |
|---|---:|---:|---:|---:|
| Clientes ativos | 187 | 42 | 43 | 59 |
| Parcela do grupo | 100% | 22,5% | 23,0% | 31,6% |

A taxa pode subir porque alguém que pulou fevereiro pode comprar em abril. Uma compra em 31 de janeiro seguida de outra em 1º de fevereiro conta em M1. Duas compras em janeiro podem contar como recompra em 30 dias sem gerar atividade em M1.

O mapa mostra até M12. Zero indica ausência de compras em mês observado. Células em branco representam meses sem acompanhamento completo. A primeira compra é recalculada dentro dos filtros, então o recorte de Hardware mede a primeira compra observada nessa categoria.

## 5. Quem priorizar para uma ação comercial?

A [consulta SQL](clientes.sql) agrupa os itens por cliente e calcula dias desde a última compra até o fim do filtro, frequência de pedidos distintos e gasto total. A função de janela `CUME_DIST()` posiciona cada cliente na distribuição do grupo. A ordem dos dias é decrescente para que compras recentes recebam pontuação maior.

O primeiro critério atendido no `CASE` determina o segmento.

| Segmento | Critério em ordem de prioridade | Clientes |
|---|---|---:|
| Compra única | Um pedido | 69 |
| Reativação | R ≤ 0,33 | 931 |
| Destaques | R, F e M acima de 0,67 | 343 |
| Alto valor | M acima de 0,67 entre os restantes | 393 |
| Recorrentes | Demais clientes | 1.261 |

Os cortes são relativos e os empates recebem a mesma posição acumulada. Mesmo que todos tenham comprado recentemente, parte do grupo pode cair em Reativação. Antes de oferecer descontos aos 931 clientes, compararia a recência com o ciclo de compra da categoria e avaliaria a margem disponível.

## 6. Quais conclusões resistem à revisão?

- **Crescimento.** A receita passou de R$ 11.075.381 em fevereiro de 2019 para R$ 12.478.204 em março, alta de 12,7%. O painel compara meses completos consecutivos e omite variações com base zero. O resultado descreve uma mudança e não identifica sua causa.
- **Mix de produtos.** Gadgets liderou em receita e Hardware em unidades. Sem custos e margens, a liderança em lucro permanece desconhecida.
- **Próximo experimento.** Sortear novos compradores elegíveis entre contato e controle. Acompanhar ambos por 30 dias e comparar a proporção de segunda compra, com intervalo de confiança e custo por compra incremental. Nenhuma campanha foi executada neste estudo.

## Reprodução e autoria

Após instalar as [dependências](requirements.txt), execute `python recompra.py` na pasta do projeto. A janela fixa de 30 dias é uma análise complementar ao painel. Para conferir os indicadores e filtros, execute `python test_dashboard.py`.

Projeto acadêmico de Mateus Ramos e Antonio Gabriel. A evolução do painel e este estudo utilizaram assistência de IA na programação, nos cálculos e na documentação. Os resultados descrevem dados simulados.
