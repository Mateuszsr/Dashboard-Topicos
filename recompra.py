"""Recompra histórica e em 30 dias na base completa, sem filtros."""
from pathlib import Path

import pandas as pd


def calcular(itens, dias=30):
    totais = itens.groupby("id_pedido").agg(
        soma=("preco_parcial", "sum"),
        declarado=("total_pedido", "first"),
        distintos=("total_pedido", "nunique"),
        preenchidos=("preco_parcial", "count"),
        linhas=("id_item", "size"),
    )
    validos = totais[
        (totais.distintos == 1)
        & (totais.preenchidos == totais.linhas)
        & ((totais.soma - totais.declarado).abs() <= 0.01)
    ]
    pedidos = (
        itens[itens.id_pedido.isin(validos.index)]
        .drop_duplicates("id_pedido")
        .sort_values(["data_pedido", "id_pedido"])
    )
    ordem = pedidos.groupby("id_cliente").cumcount()
    primeira = pedidos[ordem == 0].set_index("id_cliente").data_pedido
    segunda = pedidos[ordem == 1].set_index("id_cliente").data_pedido
    janela = pd.Timedelta(days=dias)
    elegiveis = primeira[primeira + janela <= pedidos.data_pedido.max()]
    prazo = segunda.reindex(elegiveis.index) - elegiveis
    return {
        "Histórico": (len(segunda), len(primeira)),
        f"Até {dias} dias": (int((prazo <= janela).sum()), len(elegiveis)),
    }


if __name__ == "__main__":
    itens = pd.read_csv(
        Path(__file__).with_name("base_dashboard.csv"),
        parse_dates=["data_pedido"],
        usecols=["id_item", "id_pedido", "id_cliente", "data_pedido",
                 "preco_parcial", "total_pedido"],
    )
    for nome, (n, total) in calcular(itens).items():
        taxa = f"{n / total:.1%}" if total else "sem observação"
        print(f"{nome}: {n}/{total} ({taxa})")
