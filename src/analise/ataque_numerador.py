"""Ataque 1 — decompor o numerador da carga. I4/G5 (ADR-004, defesa 3).

A objeção: carga alta pode ser porque a operadora é pequena (denominador) ou porque teve
um evento caro isolado (numerador) — e se for o segundo, o achado é sobre azar pontual,
não sobre saúde financeira, e vale muito menos. O método é o mesmo da medição preliminar
da fase de seleção (`docs/07-selecao-do-problema.md`), para que o resultado seja
comparável com ela.

Três leituras decidem, na mesma tabela: (1) os dois lados da razão se movem, ou só um?
(2) o que sobe de C1 a C5 é volume de atendimento ou preço por atendimento? (3) a
concentração na maior GRU cresce ou cai com a carga — um choque isolado concentraria,
saúde financeira estrutural, não.

**Regra de contagem de atendimentos:** contam-se os atendimentos **que compõem as GRUs**
da operadora-ano — as linhas com `NUMERO_GRU` preenchido —, e não toda linha de
atendimento do ano. O numerador da carga é o valor das GRUs emitidas; dividir esse valor
também pelos atendimentos que ainda não têm GRU (cerca de um quarto das linhas) mede o
preço contra atendimentos que não fazem parte dele.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.comum.config import ANALITICO, CONFORMADO, TABELAS, parametros
from src.comum.registro import Execucao

PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
ATENDIMENTOS = CONFORMADO / "ressarcimento" / "atendimentos.parquet"
GRU_COMPLETA = CONFORMADO / "ressarcimento" / "gru.parquet"
TABELA_SAIDA = TABELAS / "ataque-numerador.csv"
TABELA_DECOMPOSICAO = TABELAS / "ataque-numerador-decomposicao.csv"


def _por_operadora_ano() -> pd.DataFrame:
    """Por operadora-ano: atendimentos que compõem as GRUs do ano e valor da maior GRU."""
    at = pd.read_parquet(ATENDIMENTOS, columns=["NUMERO_GRU"])
    atendimentos_por_gru = (at[at["NUMERO_GRU"].notna()]
                            .groupby("NUMERO_GRU", observed=True).size()
                            .rename("n_atendimentos"))

    gru = pd.read_parquet(GRU_COMPLETA, columns=["NUMERO_GRU", "REGISTRO_OPERADORA",
                                                    "COMPETENCIA", "VALOR_ORIGINAL_GRU"])
    gru["ano"] = gru["COMPETENCIA"].str.slice(0, 4).astype(int)
    gru = gru.merge(atendimentos_por_gru, left_on="NUMERO_GRU", right_index=True,
                    how="left", validate="one_to_one")
    assert gru["n_atendimentos"].notna().all(), \
        "GRU sem nenhuma linha de atendimento — junção com lado vazio é erro, não zero"

    return (gru.groupby(["REGISTRO_OPERADORA", "ano"], observed=True)
               .agg(n_atendimentos=("n_atendimentos", "sum"),
                    maior_gru_do_ano=("VALOR_ORIGINAL_GRU", "max"))
               .reset_index())


def main() -> int:
    with Execucao("i4_ataque_numerador") as execucao:
        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        execucao.entrada(ATENDIMENTOS)
        execucao.entrada(GRU_COMPLETA)
        p = parametros()
        faixas = p["metrica"]["faixas"]

        painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
        painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0

        df = painel.merge(_por_operadora_ano(), on=["REGISTRO_OPERADORA", "ano"],
                          how="left", validate="one_to_one")
        assert df["n_atendimentos"].notna().all(), \
            "operadora-ano do painel sem atendimento — junção com lado vazio é erro, não zero"

        df["r_por_atendimento"] = df["cobrado_ano"] / df["n_atendimentos"]
        df["concentracao_maior_gru"] = df["maior_gru_do_ano"] / df["cobrado_ano"]
        df["faixa_carga"] = pd.qcut(df["carga"], faixas, labels=[f"C{i+1}" for i in range(faixas)])

        tabela = df.groupby("faixa_carga", observed=True).agg(
            n=("REGISTRO_OPERADORA", "size"),
            porte_mediano=("receita_anual", "median"),
            cobrado_mediano=("cobrado_ano", "median"),
            atendimentos_mediana=("n_atendimentos", "median"),
            r_por_atendimento_mediano=("r_por_atendimento", "median"),
            concentracao_mediana=("concentracao_maior_gru", "median"),
            grus_mediana=("n_gru", "median"),
            taxa_divida_ativa=("tem_divida_ativa", "mean"),
        ).reset_index().sort_values("faixa_carga")

        # Quanto da variação do cobrado é volume (nº de atendimentos) e quanto é preço
        # (R$ por atendimento)? log(cobrado) = log(atendimentos) + log(preço) é identidade,
        # então var(log cobrado) = var(volume) + var(preço) + 2·cov. A covariância é
        # repartida em partes iguais entre os dois lados — as duas frações somam 1.
        log_atend = np.log(df["n_atendimentos"])
        log_preco = np.log(df["r_por_atendimento"])
        var_total = np.log(df["cobrado_ano"]).var()
        covariancia = np.cov(log_atend, log_preco)[0, 1]
        fracao_volume = float((log_atend.var() + covariancia) / var_total)
        fracao_preco = float((log_preco.var() + covariancia) / var_total)

        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)

        c1, c5 = tabela.iloc[0], tabela.iloc[-1]
        componentes = [
            ("porte (receita anual, mediana)", "porte_mediano", None),
            ("cobrado no ano (mediana)", "cobrado_mediano", None),
            ("volume: atendimentos nas GRUs (mediana)", "atendimentos_mediana", fracao_volume),
            ("preço: R$ por atendimento (mediana)", "r_por_atendimento_mediano", fracao_preco),
            ("concentração na maior GRU (mediana)", "concentracao_mediana", None),
        ]
        decomposicao = pd.DataFrame([{
            "componente": rotulo,
            "c1": round(float(c1[coluna]), 4), "c5": round(float(c5[coluna]), 4),
            "razao_c5_c1": round(float(c5[coluna] / c1[coluna]), 3),
            "fracao_da_variancia_do_log_cobrado": None if fracao is None else round(fracao, 4),
        } for rotulo, coluna, fracao in componentes])
        decomposicao.to_csv(TABELA_DECOMPOSICAO, index=False)
        execucao.saida(TABELA_DECOMPOSICAO)

        execucao.evento("ataque ao numerador concluído", fracao_volume=round(fracao_volume, 4),
                         fracao_preco=round(fracao_preco, 4),
                         concentracao_c1=round(float(c1["concentracao_mediana"]), 4),
                         concentracao_c5=round(float(c5["concentracao_mediana"]), 4))
        print(tabela.to_string(index=False))
        print()
        print(decomposicao.to_string(index=False))
        print(f"[ataque_numerador] {TABELA_SAIDA.name}, {TABELA_DECOMPOSICAO.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
