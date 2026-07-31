# Arquitetura

## Visão geral do pipeline

```
data/ERP.xlsx  ──┐
                  ├──▶ importar.py ──▶ tratamento.py ──┐
data/Banco.xlsx ──┘                                    │
                                                          ▼
                                                  conciliacao.py
                                                          │
                                    ┌─────────────────────┼─────────────────────┐
                                    ▼                     ▼                     ▼
                            indicadores.py            db.py            (dataframe em memória)
                                    │                     │                     │
                                    ▼                     ▼                     ▼
                            relatorio.py         reconciliation.db     dashboard_html.py
                                    │              (SQLite)                    │
                                    ▼                     ▼                     ▼
                    output/divergencias.xlsx    sql/queries.sql +      output/dashboard.html
                                                  ia_agente.py
                                    │
                                    ▼
                            notificacao.py (e-mail, opcional)
```

## Por que essa divisão em módulos

Cada etapa do pipeline vive em um arquivo próprio e recebe/devolve
`pandas.DataFrame` (ou o dataclass `KPIs`), sem estado global. Isso
permite:

- **Testar cada etapa isoladamente** (ver `tests/test_conciliacao.py`)
- **Trocar uma peça sem afetar as outras** — ex: trocar a fonte de dados
  de Excel para uma API, sem tocar em `conciliacao.py`
- **Reuso** — o mesmo `df_conciliacao` alimenta o Excel, o HTML, o SQLite
  e o agente de IA

## Descrição dos módulos (`src/`)

| Módulo | Responsabilidade |
|---|---|
| `importar.py` | Lê os arquivos de origem (.xlsx) e valida o formato |
| `tratamento.py` | Limpeza, padronização e criação da chave de comparação |
| `conciliacao.py` | Motor de cruzamento ERP x Banco e classificação de status |
| `indicadores.py` | Cálculo dos KPIs de negócio (dataclass `KPIs`) |
| `relatorio.py` | Geração do Excel final (fórmulas, formatação, gráficos) |
| `dashboard_html.py` | Geração do dashboard HTML autocontido (Chart.js) |
| `db.py` | Persistência em SQLite (schema + carga dos DataFrames) |
| `ia_agente.py` | Agente de IA (Claude) com tool use para consultar o SQLite |
| `notificacao.py` | Envio de e-mail de resumo via SMTP |
| `gerar_dados_ficticios.py` | Gera a massa de dados de demonstração (não faz parte do pipeline real) |

## Fluxo de dados

1. **Ingestão**: `importar.py` lê `ERP.xlsx` e `Banco.xlsx`, valida colunas
   obrigatórias e devolve DataFrames com uma coluna `origem`.
2. **Tratamento**: `tratamento.py` converte tipos, remove duplicidade
   exata, padroniza texto e cria `chave_conciliacao`.
3. **Conciliação**: `conciliacao.py` faz um `outer merge` por `documento`
   e classifica cada linha conforme as regras de negócio
   (`docs/regras_negocio.md`).
4. **Indicadores**: `indicadores.py` agrega o resultado em um objeto
   `KPIs` (dataclass), usado por todos os outputs.
5. **Saídas**, em paralelo, todas a partir do mesmo `df_conciliacao`:
   - `relatorio.py` → Excel com fórmulas nativas (recalcula ao editar)
   - `dashboard_html.py` → HTML com Chart.js, filtrável no navegador
   - `db.py` → SQLite, para SQL puro e para o agente de IA
6. **Notificação**: `notificacao.py` envia e-mail (opcional, via `--enviar-email`)

## Decisões técnicas

- **SQLite em vez de um banco gerenciado**: o projeto é local/portável,
  sem infraestrutura. Em produção, o mesmo `db.py` poderia apontar para
  Postgres/SQL Server trocando a connection string.
- **Excel gerado com fórmulas (`openpyxl`), não valores fixos**: os
  cartões de KPI na aba "Resumo" recalculam automaticamente se alguém
  editar a tabela de apoio — comportamento esperado por um analista
  financeiro que vai auditar a planilha.
- **Dashboard HTML autocontido**: não depende de servidor, pode ser
  aberto localmente ou publicado em GitHub Pages para portfólio.
- **Agente de IA com tool use, não com o dado inteiro no prompt**: o
  agente consulta o SQLite via SQL gerado por ele mesmo (com validação
  de segurança — só permite `SELECT`), o que escala para bases muito
  maiores do que caberia em um prompt.

## Diagrama Entidade-Relacionamento (SQLite)

```
lancamentos_erp          lancamentos_banco           conciliacao
────────────────         ─────────────────           ───────────────────
documento (PK lógica)    documento (PK lógica)        documento
data                     data                         status_conciliacao
categoria                categoria                    data_erp / data_banco
valor                    valor                         valor_erp / valor_banco
contraparte               contraparte                   contraparte_erp/_banco
historico                 historico                     categoria_erp/_banco
centro_custo               centro_custo                  centro_custo_erp
origem                     origem                        diferenca_valor
chave_conciliacao          chave_conciliacao             diferenca_dias
```
