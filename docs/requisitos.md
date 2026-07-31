# Requisitos do Projeto

## 1. Objetivo

Automatizar a conciliação financeira entre os lançamentos registrados no
ERP e os lançamentos do extrato bancário, eliminando o processo manual em
planilha, reduzindo o tempo de fechamento contábil/financeiro e dando
visibilidade (via dashboard) para a área de auditoria e controladoria.

## 2. Escopo

### Dentro do escopo
- Importação de lançamentos do ERP e do Banco (formato .xlsx)
- Tratamento e padronização dos dados (datas, valores, texto)
- Conciliação automática por documento, com tolerância de valor e prazo
- Classificação de cada lançamento (conciliado, divergente, pendente)
- Cálculo de KPIs de conciliação
- Geração de relatório em Excel com gráficos
- Geração de dashboard interativo em HTML
- Persistência em banco SQL para consultas analíticas
- Agente de IA para perguntas em linguagem natural sobre os dados
- Envio automático de e-mail de resumo (opcional)
- Trilha de auditoria (log de execução)

### Fora do escopo (possíveis evoluções futuras)
- Integração direta com APIs de ERP (SAP, TOTVS, Oracle) — hoje via arquivo
- Leitura de extratos em formato OFX/CNAB nativo
- Autenticação/multiusuário
- Agendamento automático (hoje é execução manual via `python main.py`,
  mas pode ser orquestrado via cron, Task Scheduler ou Airflow)

## 3. Requisitos Funcionais

| ID | Requisito |
|----|-----------|
| RF01 | O sistema deve importar arquivos .xlsx do ERP e do Banco |
| RF02 | O sistema deve validar se as colunas obrigatórias estão presentes |
| RF03 | O sistema deve padronizar texto (maiúsculas, sem acento) para comparação |
| RF04 | O sistema deve identificar e remover duplicidades exatas |
| RF05 | O sistema deve cruzar os lançamentos por número de documento |
| RF06 | O sistema deve classificar cada lançamento em 5 status possíveis |
| RF07 | O sistema deve aplicar tolerância de R$ 0,05 para diferenças de valor |
| RF08 | O sistema deve aplicar tolerância de 3 dias para diferenças de data |
| RF09 | O sistema deve calcular KPIs agregados (taxa de conciliação, valores, etc.) |
| RF10 | O sistema deve gerar um relatório Excel com abas Resumo/Detalhe/Divergências |
| RF11 | O sistema deve gerar um dashboard HTML navegável e filtrável |
| RF12 | O sistema deve persistir os dados em SQLite para consultas SQL |
| RF13 | O sistema deve permitir perguntas em linguagem natural via agente de IA |
| RF14 | O sistema deve registrar log de auditoria de cada execução |
| RF15 | O sistema deve, opcionalmente, enviar e-mail de resumo ao final |

## 4. Requisitos Não Funcionais

| ID | Requisito |
|----|-----------|
| RNF01 | O pipeline deve rodar localmente sem dependência de serviços pagos (exceto IA) |
| RNF02 | O tempo de execução para ~800 lançamentos deve ser inferior a 10 segundos |
| RNF03 | O código deve ser modular (cada etapa em um arquivo próprio, testável isoladamente) |
| RNF04 | O projeto deve ter cobertura de testes automatizados no motor de conciliação |
| RNF05 | O dashboard HTML deve ser autocontido (abrir sem servidor, sem instalação) |

## 5. Stakeholders

- **Analista Financeiro / Business Analyst**: usa o relatório para o fechamento mensal
- **Controladoria / Auditoria**: usa o dashboard e o SQL para investigar divergências
- **Gestão**: recebe o e-mail de resumo com os KPIs principais
