"""Endereços das quatro fontes e da referência de reconciliação, num só lugar.

Descobertos por navegação direta do portal `dadosabertos.ans.gov.br` nesta iteração —
não copiados de fase anterior, porque o portal reescreve os arquivos no lugar e o
endereço de hoje pode ter tamanho diferente do de ontem (ADR-003). `iep` e `diops`
resolvem sua lista de arquivos **dinamicamente** contra o índice do servidor, em vez de
hard-coded, porque a lista muda a cada competência nova publicada.
"""
from __future__ import annotations

RAIZ_PDA = "https://dadosabertos.ans.gov.br/FTP/PDA"

RESSARCIMENTO_URL = f"{RAIZ_PDA}/dados_ressarcimento_SUS_operadora_planos_saude/ressarc_SUS_operadora_plano.zip"

DIOPS_BASE = f"{RAIZ_PDA}/demonstracoes_contabeis"
DIOPS_ANOS = list(range(2015, 2026))  # 2015..2025 — período declarado em config/fontes.yml
DIOPS_TRIMESTRES = [1, 2, 3, 4]

IEP_DIRETORIO = f"{RAIZ_PDA}/ressarcimento_ao_SUS_indice_efetivo_pagamento/"

CADOP_ATIVAS_URL = f"{RAIZ_PDA}/operadoras_de_plano_de_saude_ativas/Relatorio_cadop.csv"
CADOP_CANCELADAS_URL = f"{RAIZ_PDA}/operadoras_de_plano_de_saude_canceladas/Relatorio_cadop_canceladas.csv"

# Não é uma das quatro fontes de modelagem — é o total acumulado que a própria ANS
# publica, usado só para reconciliar a soma própria contra o número oficial (RQ3).
RECONCILIACAO_URL = f"{RAIZ_PDA}/ressarcimento_ao_SUS_cobranca_arrecadacao/PDA_Cobranca_e_Arrecadacao_SUS.csv"


def diops_url(ano: int, trimestre: int) -> str:
    return f"{DIOPS_BASE}/{ano}/{trimestre}T{ano}.zip"
