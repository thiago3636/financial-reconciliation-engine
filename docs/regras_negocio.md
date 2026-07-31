# Regras de Negócio

## RN01 — Chave de cruzamento (matching)

O cruzamento primário entre ERP e Banco é feito pelo **número de
documento** (`documento`). Esse é o identificador mais confiável
disponível nos dois sistemas de origem.

> Evolução futura: para bases sem número de documento comum, o motor
> pode ser adaptado para casar por `chave_conciliacao` (contraparte +
> valor + categoria), calculada em `tratamento.py`.

## RN02 — Tolerância de valor

Diferenças de valor de até **R$ 0,05** entre ERP e Banco são consideradas
arredondamento e **não** geram divergência — o lançamento é classificado
como `CONCILIADO`. Acima disso, o status é `DIVERGENCIA_VALOR`.

*Racional: arredondamentos de centavos são comuns em cálculo de juros,
IOF e taxas, e não representam risco de auditoria.*

## RN03 — Tolerância de prazo (D+N)

Diferenças de data de até **3 dias corridos** entre o lançamento no ERP e
a compensação no banco são consideradas normais (prazo de compensação
bancária) e o lançamento é `CONCILIADO`. Acima de 3 dias, o status é
`DIVERGENCIA_DATA`.

*Racional: TEDs e boletos podem levar até D+2/D+3 para compensar,
especialmente em finais de semana e feriados.*

## RN04 — Lançamento somente no ERP (`SOMENTE_ERP`)

Indica um lançamento registrado contabilmente mas que ainda não foi
identificado no extrato bancário. Pode significar:
- Pagamento/recebimento ainda não compensado
- Cheque não descontado
- Erro de escrituração (lançamento indevido no ERP)

**Ação recomendada:** aguardar D+3; se persistir, investigar.

## RN05 — Lançamento somente no Banco (`SOMENTE_BANCO`)

Indica um valor movimentado na conta bancária sem lançamento
correspondente no ERP. Pode significar:
- Tarifa bancária não escriturada
- Lançamento de terceiros (erro do banco)
- Receita/despesa não contabilizada

**Ação recomendada:** investigar e lançar no ERP, ou contestar junto ao banco.

## RN06 — Duplicidade

Duas ocorrências com a mesma `chave_conciliacao` na mesma origem (ERP ou
Banco) são marcadas com `possivel_duplicidade = True` pelo módulo
`conciliacao.marcar_duplicidades`. Isso não afeta o status de conciliação
diretamente, mas deve ser destacado no relatório para revisão manual.

## RN07 — Padronização de texto

Todo texto usado para comparação (contraparte, categoria, histórico,
centro de custo) é convertido para **maiúsculas** e tem **acentos
removidos** antes da comparação, para evitar falsos negativos causados
por diferenças de digitação entre os sistemas (ex: "José" vs "JOSE").

## RN08 — Classificação final (ordem de prioridade)

Para cada par ERP x Banco casado pelo documento, a classificação segue
esta ordem de prioridade:

1. Existe só de um lado? → `SOMENTE_ERP` / `SOMENTE_BANCO`
2. Diferença de valor > tolerância? → `DIVERGENCIA_VALOR`
3. Diferença de data > tolerância? → `DIVERGENCIA_DATA`
4. Caso contrário → `CONCILIADO`

Ou seja, divergência de valor tem prioridade sobre divergência de data —
um lançamento com os dois problemas é reportado primeiro como divergência
de valor, por ser financeiramente mais crítico.
