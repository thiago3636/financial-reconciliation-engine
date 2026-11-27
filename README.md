# 💰 Financial Reconciliation Engine

<p align="center"><a href="https://conciliacao-thiago.streamlit.app/"><img src="https://static.streamlit.io/badges/streamlit_badge_black_white.svg" alt="Abrir no Streamlit"></a><br><b>🚀 <a href="https://conciliacao-thiago.streamlit.app/">Ver app ao vivo</a></b> — envie suas planilhas ou use a base de exemplo, ajuste as tolerâncias e baixe o Excel de divergências</p>


Motor de conciliação financeira ponta a ponta: cruza lançamentos do ERP
com o extrato bancário, identifica divergências, calcula KPIs, gera
dashboards (Excel + HTML) e responde perguntas sobre os dados via IA —
tudo com um único comando.

> Projeto de portfólio para a área de **Business Analytics / Auditoria de
> Faturamento / Controladoria**, simulando um problema real de fechamento
> financeiro mensal.

---

## 📸 O que ele entrega

| Entrega | Onde |
|---|---|
| 📊 Relatório Excel com KPIs, gráficos e fórmulas nativas | `output/divergencias.xlsx` |
| 🌐 Dashboard HTML interativo (filtro, gráficos) | `output/dashboard.html` |
| 🗃️ Banco SQLite consultável via SQL | `output/reconciliation.db` |
| 🤖 Agente de IA para perguntas em linguagem natural | `src/ia_agente.py` |
| 📧 E-mail automático de resumo (opcional) | `src/notificacao.py` |
| 📝 Log de auditoria de cada execução | `output/pipeline.log` + aba "Log de Auditoria" no Excel |
| 📑 Documentação de requisitos, regras de negócio e arquitetura | `docs/` |
| ✅ Testes automatizados do motor de conciliação | `tests/` (12 testes, `pytest`) |

---

## 🧠 O problema que ele resolve

Toda empresa precisa garantir que **o que está contabilizado no ERP bate
com o que efetivamente aconteceu no banco**. Esse processo, quando feito
manualmente em planilha, é lento, sujeito a erro humano e não escala.

Este projeto automatiza isso:

```
ERP.xlsx  ─┐
            ├──▶  Importar → Tratar → Conciliar → KPIs  ──▶  Excel + HTML + SQL + IA
Banco.xlsx ─┘
```

Cada lançamento é classificado em um destes status:

- ✅ **CONCILIADO** — bate perfeitamente (com tolerância de R$ 0,05 e 3 dias de prazo)
- 🔴 **DIVERGENCIA_VALOR** — mesmo documento, valor diferente
- 🟡 **DIVERGENCIA_DATA** — mesmo documento, data fora do prazo de compensação
- 🟠 **SOMENTE_ERP** — lançado no ERP, ainda não identificado no banco
- 🟠 **SOMENTE_BANCO** — movimentou no banco, não lançado no ERP

As regras completas estão documentadas em [`docs/regras_negocio.md`](docs/regras_negocio.md).

---

## 🗂️ Estrutura do projeto

```
financial-reconciliation-engine/
│
├── data/                     # Dados de origem (ERP.xlsx, Banco.xlsx)
├── output/                   # Gerado pelo pipeline (Excel, HTML, SQLite, log)
│
├── src/
│   ├── importar.py           # Leitura e validação dos arquivos de origem
│   ├── tratamento.py         # Limpeza, padronização, chave de comparação
│   ├── conciliacao.py        # Motor de cruzamento ERP x Banco
│   ├── indicadores.py        # Cálculo dos KPIs
│   ├── relatorio.py          # Geração do Excel (fórmulas + gráficos)
│   ├── dashboard_html.py     # Geração do dashboard HTML (Chart.js)
│   ├── db.py                 # Persistência em SQLite
│   ├── ia_agente.py          # Agente de IA (Claude + tool use + SQL)
│   ├── notificacao.py        # Envio de e-mail de resumo (SMTP)
│   └── gerar_dados_ficticios.py  # Gera a massa de dados de demonstração
│
├── sql/
│   ├── schema.sql             # Estrutura das tabelas
│   └── queries.sql            # 10 consultas de análise/auditoria prontas
│
├── dashboard/
│   └── README_POWERBI.md      # Guia para montar a versão em Power BI
│
├── docs/
│   ├── requisitos.md           # Requisitos funcionais e não funcionais
│   ├── regras_negocio.md       # Regras de tolerância e classificação
│   └── arquitetura.md           # Diagrama de fluxo e decisões técnicas
│
├── tests/
│   └── test_conciliacao.py     # 12 testes automatizados (pytest)
│
├── main.py                     # Orquestrador — ponto de entrada
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## 🚀 Como rodar

### 1. Clonar e instalar dependências
```bash
git clone https://github.com/SEU-USUARIO/financial-reconciliation-engine.git
cd financial-reconciliation-engine
pip install -r requirements.txt
```

### 2. (Opcional) Gerar novos dados fictícios
Os arquivos `data/ERP.xlsx` e `data/Banco.xlsx` já vêm prontos no repositório.
Para gerar uma nova massa de dados aleatória:
```bash
python src/gerar_dados_ficticios.py
```

### 3. Rodar o pipeline completo
```bash
python main.py
```
Isso gera automaticamente:
- `output/divergencias.xlsx`
- `output/dashboard.html`
- `output/reconciliation.db`
- `output/pipeline.log`

### 4. Rodar os testes
```bash
pytest tests/ -v
```

### 5. Usar o agente de IA
```bash
export ANTHROPIC_API_KEY="sua-chave-aqui"
python src/ia_agente.py "Quais as 5 maiores divergências de valor?"

# ou modo interativo (chat):
python src/ia_agente.py
```

Exemplos de perguntas que o agente responde consultando o banco em tempo real:
- *"Qual a taxa de conciliação atual?"*
- *"Quais lançamentos estão pendentes há mais tempo?"*
- *"Quais categorias têm mais divergência de valor?"*
- *"Existe alguma contraparte com valores muito divergentes?"*

### 6. Enviar e-mail de resumo (opcional)
```bash
export SMTP_HOST="smtp.seudominio.com"
export SMTP_USER="usuario@dominio.com"
export SMTP_PASSWORD="sua-senha"
export EMAIL_DESTINATARIO="financeiro@dominio.com"
python main.py --enviar-email
```

### 7. Consultas SQL diretas
```bash
sqlite3 output/reconciliation.db < sql/queries.sql
```

### 8. Dashboard em Power BI
Veja o guia completo em [`dashboard/README_POWERBI.md`](dashboard/README_POWERBI.md).

---

## 🛠️ Stack técnica

- **Python** (pandas, openpyxl, sqlite3) — pipeline de dados
- **SQL** — persistência e consultas analíticas
- **Excel (openpyxl)** — relatório com fórmulas nativas, não valores fixos
- **HTML/CSS/JS (Chart.js, embutido inline)** — dashboard 100% autocontido, funciona offline
- **Anthropic API (Claude, tool use)** — agente de IA sobre os dados
- **pytest** — testes automatizados
- **SMTP** — automação de notificação por e-mail

> **Nota sobre o dashboard HTML:** o Chart.js é embutido diretamente no
> arquivo (`src/vendor/chart.umd.min.js` → injetado dentro de
> `output/dashboard.html`), em vez de carregado via CDN. Isso evita telas
> em branco quando o arquivo é aberto em ambientes sem internet, atrás de
> proxy corporativo, ou em visualizadores sandboxed que bloqueiam scripts
> externos — o `.html` gerado funciona sozinho, sem nenhuma dependência
> externa.

---

## 📈 Exemplo de saída (dados fictícios inclusos)

Com a massa de dados de demonstração incluída no repositório, o pipeline
processa ~428 lançamentos e chega a resultados como:

| KPI | Valor |
|---|---|
| Taxa de Conciliação | ~77% |
| Divergências de Valor | ~16 |
| Divergências de Data | ~15 |
| Pendentes (ERP + Banco) | ~69 |

*(os números variam a cada geração de dados fictícios, já que são aleatórios)*

---

## 👤 Sobre o projeto

Este repositório foi construído como peça de portfólio para demonstrar,
de ponta a ponta, a capacidade de resolver um problema real de negócio
combinando **Python, SQL, Excel, dashboards e IA** — o perfil esperado de
um Business Analyst atuando com auditoria de faturamento e reconciliação
financeira.

Licença: [MIT](LICENSE)
