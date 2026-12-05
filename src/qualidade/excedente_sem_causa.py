"""Parcela do valor cobrado que excede a soma dos atendimentos que a compõe — RQ11.

Pendência conhecida, declarada com destaque no relatório de insights, e que precisa da
mesma origem única de número que todo o resto do projeto: publicada aqui em vez de
citada de uma conta feita fora do pipeline.

Por GRU: `VALOR_ORIGINAL_GRU` deveria ser a soma de `VALOR_COBRADO` das linhas de
atendimento que a guia consolida. Quando o valor da guia excede essa soma além da
tolerância de arredondamento, sobra um excedente sem causa identificada.

Duas escolhas que mudam o número, declaradas porque uma versão anterior deste módulo
errou as duas:

- **A coluna somada é `VALOR_COBRADO`, não `VALOR_ATENDIMENTO`.** O valor do atendimento
  é o custo do procedimento; o cobrado é o que de fato entrou na guia. Contra
  `VALOR_ATENDIMENTO` a diferença aparece nos dois sentidos (dezenas de milhares de GRUs
  com soma maior que a guia), o que mostra que ela não é a base da cobrança. Contra
  `VALOR_COBRADO` a diferença é praticamente de sentido único — é isso que faz dela uma
  anomalia e não ruído.
- **Há tolerância de centavos** (`config/parametros.yml: excedente.tolerancia_reais`).
  Soma de ponto flutuante sobre dezenas de linhas produz resíduos de frações de centavo;
  comparar com `> 0` conta esse resíduo como excedente.

O sentido oposto (soma dos atendimentos maior que a guia) é publicado ao lado, para que a
assimetria seja conferível.
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import CONFORMADO, TABELAS, parametros
from src.comum.registro import Execucao

ATENDIMENTOS = CONFORMADO / "ressarcimento" / "atendimentos.parquet"
TABELA_SAIDA = TABELAS / "excedente-sem-causa.csv"


def calcular(tolerancia: float) -> dict:
    at = pd.read_parquet(ATENDIMENTOS, columns=["NUMERO_GRU", "VALOR_COBRADO",
                                                  "VALOR_ORIGINAL_GRU"])
    com_gru = at[at["NUMERO_GRU"].notna()]
    assert not com_gru.empty, "nenhum atendimento com GRU — lado vazio é erro, não zero"

    por_gru = com_gru.groupby("NUMERO_GRU", observed=True)
    valores_distintos = por_gru["VALOR_ORIGINAL_GRU"].nunique()
    assert (valores_distintos <= 1).all(), \
        "GRU com mais de um VALOR_ORIGINAL_GRU — a deduplicação pela chave deixaria de valer"

    valor_gru = por_gru["VALOR_ORIGINAL_GRU"].first()
    soma_cobrado = por_gru["VALOR_COBRADO"].sum()
    diferenca = valor_gru - soma_cobrado

    excesso = diferenca[diferenca > tolerancia]
    oposto = -diferenca[diferenca < -tolerancia]
    cobrado_total = float(valor_gru.sum())

    return {
        "grus_totais": int(len(valor_gru)),
        "grus_com_excesso": int(len(excesso)),
        "pct_grus_com_excesso": round(len(excesso) / len(valor_gru) * 100, 2),
        "excesso_total_reais": round(float(excesso.sum()), 2),
        "pct_do_valor_cobrado": round(float(excesso.sum()) / cobrado_total * 100, 2),
        "grus_no_sentido_oposto": int(len(oposto)),
        "valor_no_sentido_oposto_reais": round(float(oposto.sum()), 2),
        "tolerancia_reais": tolerancia,
    }


def main() -> int:
    tolerancia = float(parametros()["excedente"]["tolerancia_reais"])
    with Execucao("i4_excedente_sem_causa") as execucao:
        execucao.entrada(ATENDIMENTOS)
        resultado = calcular(tolerancia)

        tabela = pd.DataFrame([resultado])
        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)

        execucao.evento("excedente sem causa calculado", **resultado)
        print(f"[excedente_sem_causa] {resultado['grus_com_excesso']} de "
              f"{resultado['grus_totais']} GRUs ({resultado['pct_grus_com_excesso']}%) "
              f"com excesso, somando R$ {resultado['excesso_total_reais']:,.2f} "
              f"({resultado['pct_do_valor_cobrado']}% do cobrado); no sentido oposto, "
              f"{resultado['grus_no_sentido_oposto']} GRUs "
              f"(R$ {resultado['valor_no_sentido_oposto_reais']:,.2f})")
        print(f"[excedente_sem_causa] {TABELA_SAIDA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
