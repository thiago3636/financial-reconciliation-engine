-- queries.sql
-- Consultas de análise e auditoria sobre o resultado da conciliação.
-- Podem ser executadas diretamente no arquivo output/reconciliation.db
-- (ex.: `sqlite3 output/reconciliation.db < sql/queries.sql`) ou usadas
-- como referência para o agente de IA em src/ia_agente.py.

-- 1. Resumo geral por status de conciliação
SELECT
    status_conciliacao,
    COUNT(*)                                   AS quantidade,
    ROUND(SUM(ABS(COALESCE(valor_erp, valor_banco))), 2) AS valor_total
FROM conciliacao
GROUP BY status_conciliacao
ORDER BY quantidade DESC;

-- 2. Taxa de conciliação (% de lançamentos conciliados sem ressalva)
SELECT
    ROUND(
        100.0 * SUM(CASE WHEN status_conciliacao = 'CONCILIADO' THEN 1 ELSE 0 END)
        / COUNT(*), 2
    ) AS taxa_conciliacao_pct
FROM conciliacao;

-- 3. Top 10 maiores divergências de valor (para priorização de auditoria)
SELECT
    documento,
    contraparte_erp,
    categoria_erp,
    valor_erp,
    valor_banco,
    diferenca_valor
FROM conciliacao
WHERE status_conciliacao = 'DIVERGENCIA_VALOR'
ORDER BY ABS(diferenca_valor) DESC
LIMIT 10;

-- 4. Lançamentos pendentes há mais tempo (só existem no ERP, não compensados)
SELECT
    documento, data_erp, contraparte_erp, categoria_erp, valor_erp
FROM conciliacao
WHERE status_conciliacao = 'SOMENTE_ERP'
ORDER BY data_erp ASC;

-- 5. Lançamentos no banco sem contrapartida no ERP (possível lançamento faltante)
SELECT
    documento, data_banco, contraparte_banco, categoria_banco, valor_banco
FROM conciliacao
WHERE status_conciliacao = 'SOMENTE_BANCO'
ORDER BY data_banco ASC;

-- 6. Divergência por categoria (para identificar processos com mais erro)
SELECT
    categoria_erp,
    status_conciliacao,
    COUNT(*) AS quantidade
FROM conciliacao
WHERE categoria_erp IS NOT NULL
GROUP BY categoria_erp, status_conciliacao
ORDER BY categoria_erp, quantidade DESC;

-- 7. Divergência por centro de custo
SELECT
    centro_custo_erp,
    status_conciliacao,
    COUNT(*) AS quantidade
FROM conciliacao
WHERE centro_custo_erp IS NOT NULL
GROUP BY centro_custo_erp, status_conciliacao
ORDER BY centro_custo_erp, quantidade DESC;

-- 8. Prazo médio de compensação (dias) por categoria
SELECT
    categoria_erp,
    ROUND(AVG(ABS(diferenca_dias)), 1) AS dias_medio
FROM conciliacao
WHERE status_conciliacao = 'DIVERGENCIA_DATA'
GROUP BY categoria_erp
ORDER BY dias_medio DESC;

-- 9. Trilha de auditoria: todos os lançamentos de uma contraparte específica
-- (troque 'NOME_DA_CONTRAPARTE' pelo valor desejado)
SELECT *
FROM conciliacao
WHERE contraparte_erp LIKE '%NOME_DA_CONTRAPARTE%'
   OR contraparte_banco LIKE '%NOME_DA_CONTRAPARTE%'
ORDER BY data_erp;

-- 10. Evolução mensal do volume conciliado vs divergente
SELECT
    strftime('%Y-%m', COALESCE(data_erp, data_banco)) AS mes,
    status_conciliacao,
    COUNT(*) AS quantidade
FROM conciliacao
GROUP BY mes, status_conciliacao
ORDER BY mes;
