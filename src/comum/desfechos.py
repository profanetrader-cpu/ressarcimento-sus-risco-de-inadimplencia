"""Estados de uma GRU — a definição única que o ADR-007 exige.

Todo módulo que precisa saber se uma guia foi paga, inscrita em dívida ativa, suspensa
ou parcelada usa `marcar_desfechos`. A mesma palavra com duas definições em dois módulos
é o tipo de divergência que só aparece quando os números deixam de fechar.
"""
from __future__ import annotations

import pandas as pd

SITUACAO_PAGO = "Pago"
SITUACAO_SCPJ = "suspenso judicialmente (SCPJ)"
PARCELAMENTO_DEFERIDO = ["DEFERIDO", "QUITADO"]


def marcar_desfechos(gru: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta a cada GRU o ano de competência e as flags de estado.

    As flags são independentes, não mutuamente exclusivas: uma GRU suspensa judicialmente
    pode também acabar inscrita em dívida ativa. Reportar a sobreposição é mais honesto
    que forçar uma categoria única (ver `docs/04-analise-exploratoria.md`, composição).
    "Pendente" é o resíduo: nenhuma das outras."""
    gru = gru.copy()
    gru["ano"] = gru["COMPETENCIA"].str.slice(0, 4).astype(int)
    gru["flag_divida_ativa"] = gru["DATA_DIVIDA_ATIVA"].notna()
    gru["flag_pago"] = gru["SITUACAO_GRU"].eq(SITUACAO_PAGO) | gru["DATA_PAGAMENTO_GRU"].notna()
    gru["flag_suspensao_judicial"] = gru["SITUACAO_GRU"].eq(SITUACAO_SCPJ)
    gru["flag_parcelamento_deferido"] = gru["STATUS_PARCELAMENTO"].isin(PARCELAMENTO_DEFERIDO)
    gru["flag_parcelamento_solicitado"] = gru["STATUS_PARCELAMENTO"].notna()
    gru["flag_pendente"] = ~(gru["flag_divida_ativa"] | gru["flag_pago"] |
                              gru["flag_suspensao_judicial"] | gru["flag_parcelamento_deferido"])
    gru["valor_pago"] = gru["VALOR_ORIGINAL_GRU"].where(gru["flag_pago"], 0.0)
    # Parcelamento deferido ou quitado não tem data de pagamento na base: a guia fica
    # com situação "Parcelado". É acordo, não calote (ADR-007) — por isso o valor é
    # separado do pago e do que ficou em aberto, em vez de cair num dos dois.
    gru["valor_parcelado"] = gru["VALOR_ORIGINAL_GRU"].where(
        gru["flag_parcelamento_deferido"] & ~gru["flag_pago"], 0.0)
    return gru
