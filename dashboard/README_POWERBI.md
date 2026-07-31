# Dashboard em Power BI

O Power BI Desktop é uma ferramenta proprietária da Microsoft e o arquivo
`.pbix` não pode ser gerado por código fora dela — por isso este projeto
entrega **dois dashboards prontos** (Excel e HTML, gerados automaticamente
pelo pipeline) e este guia para você montar a versão em Power BI em
poucos minutos, usando exatamente os mesmos dados.

## Passo a passo

### 1. Gere os dados
Rode o pipeline normalmente:
```bash
python main.py
```
Isso cria `output/reconciliation.db` (SQLite) e `output/divergencias.xlsx`.

### 2. Conecte o Power BI à fonte de dados
No Power BI Desktop: **Obter Dados → Banco de Dados → SQLite Database**
(pode ser necessário instalar o driver ODBC do SQLite) e aponte para
`output/reconciliation.db`.

Alternativa mais simples: **Obter Dados → Pasta de Trabalho do Excel** e
aponte direto para `output/divergencias.xlsx`, importando a aba
"Conciliação Completa".

### 3. Tabelas a importar
- `conciliacao` (ou aba "Conciliação Completa") — tabela fato
- `lancamentos_erp` e `lancamentos_banco` — dimensões auxiliares, se quiser detalhar

### 4. Medidas DAX sugeridas
```dax
Taxa de Conciliação =
DIVIDE(
    CALCULATE(COUNTROWS(conciliacao), conciliacao[status_conciliacao] = "CONCILIADO"),
    COUNTROWS(conciliacao)
)

Total Divergente (R$) =
CALCULATE(
    SUM(conciliacao[diferenca_valor]),
    conciliacao[status_conciliacao] = "DIVERGENCIA_VALOR"
)

Qtd Pendentes =
CALCULATE(
    COUNTROWS(conciliacao),
    conciliacao[status_conciliacao] IN {"SOMENTE_ERP", "SOMENTE_BANCO"}
)
```

### 5. Visuais recomendados
- **Cartões**: Taxa de Conciliação, Total de Lançamentos, Qtd Pendentes
- **Gráfico de rosca**: distribuição por `status_conciliacao`
- **Gráfico de barras horizontais**: divergências por `categoria_erp`
- **Tabela**: detalhe das divergências, com segmentação por `centro_custo_erp`
- **Segmentação de dados (slicer)**: por período (`data_erp`) e por status

### 6. Publicação
Salve como `dashboard.pbix` na raiz da pasta `dashboard/` deste projeto,
e se quiser publicar, use **Arquivo → Publicar → Power BI Service**.

---

> Por que o projeto não traz um `.pbix` pronto: o formato é binário e
> proprietário — gerá-lo programaticamente exigiria o Power BI Desktop
> instalado (Windows apenas) rodando fora deste ambiente. Os dashboards
> em Excel (`output/divergencias.xlsx`) e HTML (`output/dashboard.html`)
> cobrem os mesmos KPIs e já vêm prontos ao rodar `python main.py`.
