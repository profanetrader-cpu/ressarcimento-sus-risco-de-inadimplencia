"""Conferência de ordem de grandeza: dívida cobrada sobre ativo total — ADR-004,
seção "Alternativas consideradas". O ADR a promete para a I3 porque "uma segunda via que
ninguém roda não é segunda via"; a primeira passada da I3 não a executou, e a lacuna foi
fechada na revisão posterior (ver `docs/08-desafios-tecnicos.md`).

Não é uma métrica candidata: ativo é estoque e a dívida do ano é fluxo, o ADR já
descarta isso como métrica primária. É só uma conferência — a carga por ativo deveria
discriminar na mesma ORDEM DE GRANDEZA que a carga por receita, mesmo sem ser idêntica,
porque as duas medem o mesmo fenômeno (exposição da dívida relativa ao porte financeiro
da operadora) por proxies diferentes de porte.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.comum.config import ANALITICO, CONFORMADO, TABELAS, parametros
from src.comum.registro import Execucao

PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
DIOPS = CONFORMADO / "diops" / "demonstracoes.parquet"
TABELA_SAIDA = TABELAS / "conferencia-ativo-total.csv"

CONTA_ATIVO_TOTAL = "1"


def _ativo_total_por_operadora_ano() -> pd.DataFrame:
    q4 = pd.read_parquet(DIOPS, columns=["REG_ANS", "ano", "trimestre",
                                           "CD_CONTA_CONTABIL", "VL_SALDO_FINAL"],
                         filters=[("trimestre", "==", 4)])
    assert not q4.empty, "DIOPS sem 4º trimestre — lado vazio é erro, não zero"
    q4["CD_CONTA_CONTABIL"] = q4["CD_CONTA_CONTABIL"].str.strip()
    ativo = (q4[q4["CD_CONTA_CONTABIL"] == CONTA_ATIVO_TOTAL]
             .groupby(["REG_ANS", "ano"], observed=True)["VL_SALDO_FINAL"]
             .sum().rename("ativo_total").reset_index())
    return ativo.rename(columns={"REG_ANS": "REGISTRO_OPERADORA"})


def conferir() -> dict:
    p = parametros()
    faixas = p["metrica"]["faixas"]

    painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
    painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0

    ativo = _ativo_total_por_operadora_ano()
    df = painel.merge(ativo, on=["REGISTRO_OPERADORA", "ano"], how="left")
    cobertura = df["ativo_total"].notna().mean()
    df = df[df["ativo_total"] > 0].copy()
    df["carga_por_ativo"] = df["cobrado_ano"] / df["ativo_total"]

    correlacao = float(np.corrcoef(np.log(df["carga"]), np.log(df["carga_por_ativo"]))[0, 1])

    faixa_ativo = pd.qcut(df["carga_por_ativo"], faixas, labels=[f"C{i+1}" for i in range(faixas)],
                           duplicates="drop")
    taxas = df.groupby(faixa_ativo, observed=True)["tem_divida_ativa"].mean()
    razao_por_ativo = float(taxas.iloc[-1] / taxas.iloc[0]) if taxas.iloc[0] else float("nan")

    mediana_carga = float(df["carga"].median())
    mediana_carga_ativo = float(df["carga_por_ativo"].median())

    return {
        "cobertura_ativo_total": round(float(cobertura), 4),
        "n_operadora_anos_com_ativo": int(len(df)),
        "correlacao_log_carga_vs_log_carga_por_ativo": round(correlacao, 4),
        "razao_c5_c1_carga_por_ativo": round(razao_por_ativo, 3) if not np.isnan(razao_por_ativo) else None,
        "mediana_carga_por_receita": mediana_carga,
        "mediana_carga_por_ativo": mediana_carga_ativo,
        "ordem_de_grandeza_consistente": bool(
            not np.isnan(razao_por_ativo) and razao_por_ativo >= 2.0 and correlacao > 0.3
        ),
    }


def main() -> int:
    with Execucao("i3_conferencia_ativo_total") as execucao:
        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        execucao.entrada(DIOPS)
        resultado = conferir()
        tabela = pd.DataFrame([resultado])
        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)
        execucao.evento("conferência dívida/ativo total concluída", **resultado)
        print(f"[conferencia_ativo_total] cobertura de ativo total no painel: "
              f"{resultado['cobertura_ativo_total']:.2%}")
        print(f"[conferencia_ativo_total] correlação log(carga) vs log(carga por ativo): "
              f"{resultado['correlacao_log_carga_vs_log_carga_por_ativo']}")
        print(f"[conferencia_ativo_total] razão C5/C1 usando ativo total como denominador: "
              f"{resultado['razao_c5_c1_carga_por_ativo']}")
        print(f"[conferencia_ativo_total] ordem de grandeza consistente com a métrica "
              f"primária: {resultado['ordem_de_grandeza_consistente']}")
        print(f"[conferencia_ativo_total] {TABELA_SAIDA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
