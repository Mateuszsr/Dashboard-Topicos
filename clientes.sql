WITH clientes AS (
  SELECT id_cliente,
         CAST(julianday(:fim) - julianday(MAX(data_pedido)) AS INTEGER) AS dias,
         COUNT(DISTINCT id_pedido) AS pedidos,
         SUM(preco_parcial) AS valor
  FROM itens
  GROUP BY id_cliente
), scores AS (
  SELECT *,
    CUME_DIST() OVER (ORDER BY dias DESC) AS r,
    CUME_DIST() OVER (ORDER BY pedidos) AS f,
    CUME_DIST() OVER (ORDER BY valor) AS m
  FROM clientes
)
SELECT *, CASE
  WHEN pedidos = 1 THEN 'Compra única'
  WHEN r <= 0.33 THEN 'Reativação'
  WHEN r > 0.67 AND f > 0.67 AND m > 0.67 THEN 'Destaques'
  WHEN m > 0.67 THEN 'Alto valor'
  ELSE 'Recorrentes'
END AS segmento
FROM scores;
