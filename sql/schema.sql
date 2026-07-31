-- schema.sql
-- Estrutura do banco SQLite usado pelo Financial Reconciliation Engine.
-- As tabelas lancamentos_erp e lancamentos_banco são recarregadas a cada
-- execução do pipeline (via pandas.to_sql), este schema documenta o
-- formato esperado e é usado para (re)criar o banco do zero.

DROP TABLE IF EXISTS lancamentos_erp;
CREATE TABLE lancamentos_erp (
    documento           TEXT,
    data                TEXT,
    categoria           TEXT,
    valor               REAL,
    contraparte         TEXT,
    historico           TEXT,
    centro_custo        TEXT,
    origem              TEXT,
    valor_abs           REAL,
    chave_conciliacao   TEXT
);

DROP TABLE IF EXISTS lancamentos_banco;
CREATE TABLE lancamentos_banco (
    documento           TEXT,
    data                TEXT,
    categoria           TEXT,
    valor               REAL,
    contraparte         TEXT,
    historico           TEXT,
    centro_custo        TEXT,
    origem              TEXT,
    valor_abs           REAL,
    chave_conciliacao   TEXT
);

DROP TABLE IF EXISTS conciliacao;
CREATE TABLE conciliacao (
    documento            TEXT,
    status_conciliacao   TEXT,
    data_erp             TEXT,
    data_banco           TEXT,
    valor_erp            REAL,
    valor_banco          REAL,
    contraparte_erp      TEXT,
    contraparte_banco    TEXT,
    categoria_erp        TEXT,
    categoria_banco      TEXT,
    centro_custo_erp     TEXT,
    diferenca_valor       REAL,
    diferenca_dias        INTEGER
);

CREATE INDEX IF NOT EXISTS idx_conciliacao_status ON conciliacao (status_conciliacao);
CREATE INDEX IF NOT EXISTS idx_conciliacao_documento ON conciliacao (documento);
