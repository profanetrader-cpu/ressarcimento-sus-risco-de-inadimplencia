"""Composição do desfecho por faixa de carga — I2/G3 (ADR-007), publicada **antes** de o
desfecho ser usado em qualquer gradiente. Código de estado agregado esconde histórias
diferentes: suspensão judicial não é insolvência, parcelamento é acordo, e uma faixa de
carga recente pode parecer "boa" só porque a dívida ainda não teve tempo de maturar.

Roda depois de `transformacao.paineis` e antes de `analise.gradiente_preliminar` — a ordem
importa e é imposta por `tarefa i2`, não só documentada.
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import ANALITICO, TABELAS, parametros
from src.comum.registro import Execucao

ENTRADA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
SAIDA = TABELAS / "composicao-desfecho-por-faixa.csv"


def compor() -> pd.DataFrame:
    p = parametros()
    faixas = p["metrica"]["faixas"]
    massa_minima = p["metrica"]["massa_minima_celula"]

    painel = pd.read_parquet(ENTRADA)
    painel["faixa_carga"] = pd.qcut(painel["carga"], faixas,
                                     labels=[f"C{i+1}" for i in range(faixas)])

    linhas = []
    for faixa, grupo in painel.groupby("faixa_carga", observed=True):
        n = len(grupo)
        linhas.append({
            "faixa_carga": faixa,
            "n_operadora_anos": n,
            "massa_suficiente": n >= massa_minima,
            "pct_divida_ativa": round((grupo["n_divida_ativa"] > 0).mean() * 100, 2),
            "pct_pago": round((grupo["n_pago"] == grupo["n_gru"]).mean() * 100, 2),
            "pct_suspensao_judicial": round((grupo["n_suspensao_judicial"] > 0).mean() * 100, 2),
            "pct_parcelamento_deferido": round((grupo["n_parcelamento_deferido"] > 0).mean() * 100, 2),
            "pct_parcelamento_solicitado": round((grupo["n_parcelamento_solicitado"] > 0).mean() * 100, 2),
            "pct_pendente": round((grupo["n_pendente"] > 0).mean() * 100, 2),
            "carga_mediana": round(grupo["carga"].median(), 6),
        })
    tabela = pd.DataFrame(linhas).sort_values("faixa_carga")
    return tabela


def main() -> int:
    with Execucao("i2_composicao_desfecho") as execucao:
        execucao.entrada(ENTRADA)
        tabela = compor()
        SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(SAIDA, index=False)
        execucao.saida(SAIDA)
        execucao.evento("composição publicada", faixas=len(tabela))
        print(tabela.to_string(index=False))
        print(f"[composicao] relatorios/tabelas/{SAIDA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
