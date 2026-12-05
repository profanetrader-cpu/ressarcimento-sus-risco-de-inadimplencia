"""Reconciliação contra o total oficial da ANS — RQ3, exigida em G2 e G4.

Toda grandeza monetária vem da soma **deduplicada por `NUMERO_GRU`** (ADR-004): somar por
linha de atendimento infla o total em três ordens de grandeza, porque o valor da GRU se
repete em cada linha que ela consolida.

A referência é `PDA_Cobranca_e_Arrecadacao_SUS.csv`, o único arquivo que a própria ANS
publica com o total acumulado desde 1999 — não é uma das quatro fontes de modelagem, é a
régua de conferência. A diferença é registrada **mesmo que não feche**.
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import CONFORMADO, DADOS_BRUTOS, TABELAS
from src.comum.csvseguro import detectar_encoding
from src.comum.desfechos import marcar_desfechos
from src.comum.registro import Execucao
from src.comum.tipos import decimal_virgula_para_float

REFERENCIA = DADOS_BRUTOS / "reconciliacao" / "PDA_Cobranca_e_Arrecadacao_SUS.csv"
GRU_PARQUET = CONFORMADO / "ressarcimento" / "gru.parquet"
ATENDIMENTOS = CONFORMADO / "ressarcimento" / "atendimentos.parquet"
TABELA_SAIDA = TABELAS / "reconciliacao.csv"
TABELA_DEDUPLICACAO = TABELAS / "deduplicacao-por-gru.csv"


def medir_deduplicacao(cobrado_deduplicado: float, grus: int) -> dict:
    """Quanto a soma erra se for feita por linha de atendimento em vez de por GRU. O fator
    em valor não é o fator em contagem: guias com mais atendimentos repetem o próprio
    valor mais vezes, e são também as de maior valor."""
    valor_por_linha = pd.read_parquet(ATENDIMENTOS, columns=["VALOR_ORIGINAL_GRU"])["VALOR_ORIGINAL_GRU"]
    linhas_com_gru = int(valor_por_linha.notna().sum())
    soma_por_linha = float(valor_por_linha.sum())
    return {
        "linhas_de_atendimento_com_gru": linhas_com_gru, "grus": grus,
        "linhas_por_gru": round(linhas_com_gru / grus, 2),
        "soma_por_linha_reais": round(soma_por_linha, 2),
        "soma_deduplicada_reais": round(cobrado_deduplicado, 2),
        "fator_de_inflacao_em_valor": round(soma_por_linha / cobrado_deduplicado, 1),
    }


def _ler_referencia() -> pd.Series:
    encoding, _ = detectar_encoding(REFERENCIA)
    q = pd.read_csv(REFERENCIA, sep=";", encoding=encoding, dtype=str)
    linha = q.iloc[0]
    return pd.Series({
        "cobrado": decimal_virgula_para_float(pd.Series([linha["VALOR_COBRADO_ACUMULADO"]])).iloc[0],
        "pago": decimal_virgula_para_float(pd.Series([linha["VALOR_PAGO_ACUMULADO"]])).iloc[0],
        "competencia_referencia": linha["COMPETENCIA"].strip('"'),
    })


def reconciliar() -> dict:
    referencia = _ler_referencia()
    gru = marcar_desfechos(pd.read_parquet(GRU_PARQUET))
    assert not gru.empty, "gru.parquet vazio — lado vazio é erro, não zero"

    cobrado_medido = float(gru["VALOR_ORIGINAL_GRU"].sum())
    pago_medido = float(gru["valor_pago"].sum())

    linhas = []
    for rotulo, medido, oficial in [
        ("cobrado", cobrado_medido, referencia["cobrado"]),
        ("pago", pago_medido, referencia["pago"]),
    ]:
        diferenca_pct = (medido - oficial) / oficial * 100 if oficial else float("nan")
        linhas.append({
            "grandeza": rotulo,
            "medido_reais": round(medido, 2),
            "oficial_reais": round(oficial, 2),
            "diferenca_pct": round(diferenca_pct, 4),
            "competencia_referencia_oficial": referencia["competencia_referencia"],
        })

    tabela = pd.DataFrame(linhas)
    TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(TABELA_SAIDA, index=False)
    deduplicacao = medir_deduplicacao(cobrado_medido, int(len(gru)))
    pd.DataFrame([deduplicacao]).to_csv(TABELA_DEDUPLICACAO, index=False)
    return {"tabela": str(TABELA_SAIDA), "linhas": linhas, "deduplicacao": deduplicacao}


def main() -> int:
    with Execucao("i1_reconciliacao") as execucao:
        execucao.entrada(REFERENCIA)
        execucao.entrada(GRU_PARQUET)
        execucao.entrada(ATENDIMENTOS)
        resultado = reconciliar()
        execucao.saida(TABELA_SAIDA)
        execucao.saida(TABELA_DEDUPLICACAO)
        d = resultado["deduplicacao"]
        execucao.evento("deduplicação medida", **d)
        print(f"[reconciliacao] somar por linha de atendimento daria R$ {d['soma_por_linha_reais']:,.2f} "
              f"— {d['fator_de_inflacao_em_valor']}× o valor deduplicado por GRU")
        for linha in resultado["linhas"]:
            print(f"[reconciliacao] {linha['grandeza']}: medido R$ {linha['medido_reais']:.2f} "
                  f"· oficial R$ {linha['oficial_reais']:.2f} · diferença "
                  f"{linha['diferenca_pct']:+.4f}%")
            execucao.evento(f"reconciliação {linha['grandeza']}", **linha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
