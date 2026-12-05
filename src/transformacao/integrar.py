"""Integração — I2/G3: agregações operadora × ano a partir das tabelas conformadas na I1,
antes de montar os painéis. Junções com cobertura declarada; nenhum lado vazio tolerado.

Três agregações, cada uma escrita em `dados/processados/2-integrado/`:

- `numerador_ressarcimento.parquet` — cobrado e desfechos por operadora-ano, da GRU deduplicada.
- `receita_diops.parquet` — receita anual (4º trimestre) com a cadeia de queda do ADR-004,
  **nível usado registrado por observação**, como o ADR exige.
- `fluxo_iep.parquet` — cobrado/pago/parcelado do ano, diferenciado do acumulado do IEP.
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import CONFORMADO, INTEGRADO
from src.comum.desfechos import marcar_desfechos
from src.comum.registro import Execucao

# Contas do plano de contas padrão da ANS, estáveis nos 11 anos do DIOPS apesar da mudança
# de layout de arquivo no 4º trimestre de 2021 — são os códigos curtos e agregados, não
# os códigos-folha longos (como "463119019"), que variam entre exercícios.
CONTA_CONTRAPRESTACOES_EFETIVAS = "311"
CONTA_RECEITA_OPERACIONAL = "31"
CONTA_RECEITA_TOTAL = "3"
# Rótulos conforme a descrição da conta no próprio arquivo da ANS: 311 "Contraprestações
# líquidas / prêmios retidos", 31 "Receitas com operações de assistência à saúde", 3 "Receitas".
CADEIA_CONTAS = [
    ("contraprestacoes_liquidas", CONTA_CONTRAPRESTACOES_EFETIVAS),
    ("receitas_assistencia_saude", CONTA_RECEITA_OPERACIONAL),
    ("receita_total", CONTA_RECEITA_TOTAL),
]


def numerador_ressarcimento() -> pd.DataFrame:
    gru = pd.read_parquet(CONFORMADO / "ressarcimento" / "gru.parquet")
    assert not gru.empty, "gru.parquet vazio — lado vazio é erro, não zero"
    gru = marcar_desfechos(gru)

    painel = gru.groupby(["REGISTRO_OPERADORA", "ano"], observed=True).agg(
        cobrado_ano=("VALOR_ORIGINAL_GRU", "sum"),
        n_gru=("NUMERO_GRU", "count"),
        n_divida_ativa=("flag_divida_ativa", "sum"),
        n_pago=("flag_pago", "sum"),
        n_suspensao_judicial=("flag_suspensao_judicial", "sum"),
        n_parcelamento_deferido=("flag_parcelamento_deferido", "sum"),
        n_parcelamento_solicitado=("flag_parcelamento_solicitado", "sum"),
        n_pendente=("flag_pendente", "sum"),
        pago_valor=("valor_pago", "sum"),
        parcelado_valor=("valor_parcelado", "sum"),
    ).reset_index()

    painel["em_aberto_valor"] = (painel["cobrado_ano"] - painel["pago_valor"]
                                 - painel["parcelado_valor"])
    painel["taxa_divida_ativa"] = painel["n_divida_ativa"] / painel["n_gru"]
    painel["adimplencia_valor"] = painel["pago_valor"] / painel["cobrado_ano"]
    return painel


def receita_diops() -> pd.DataFrame:
    # Filtro e projeção empurrados para a leitura: só o 4º trimestre e só as colunas da
    # cadeia de queda entram em memória — não os 30 milhões de lançamentos da série.
    q4 = pd.read_parquet(CONFORMADO / "diops" / "demonstracoes.parquet",
                         columns=["REG_ANS", "ano", "trimestre", "CD_CONTA_CONTABIL",
                                  "VL_SALDO_FINAL"],
                         filters=[("trimestre", "==", 4)])
    assert not q4.empty, "DIOPS sem 4º trimestre — lado vazio é erro, não zero"
    q4["CD_CONTA_CONTABIL"] = q4["CD_CONTA_CONTABIL"].str.strip()

    largo = None
    for rotulo, conta in CADEIA_CONTAS:
        fatia = (q4[q4["CD_CONTA_CONTABIL"] == conta]
                 .groupby(["REG_ANS", "ano"], observed=True)["VL_SALDO_FINAL"]
                 .sum().rename(rotulo).reset_index())
        largo = fatia if largo is None else largo.merge(fatia, on=["REG_ANS", "ano"], how="outer")

    def escolher(linha):
        for rotulo, _ in CADEIA_CONTAS:
            v = linha[rotulo]
            if pd.notna(v) and v > 0:
                return pd.Series({"receita_anual": v, "nivel_receita": rotulo})
        return pd.Series({"receita_anual": None, "nivel_receita": "ausente"})

    escolhido = largo.apply(escolher, axis=1)
    resultado = pd.concat([largo[["REG_ANS", "ano"]], escolhido], axis=1)
    resultado = resultado.rename(columns={"REG_ANS": "REGISTRO_OPERADORA"})
    return resultado


def fluxo_iep() -> pd.DataFrame:
    iep = pd.read_parquet(CONFORMADO / "iep" / "indice.parquet")
    iep["ano"] = iep["COMPETENCIA"].str.slice(0, 4).astype(int)
    # Última competência observada de cada ano — o acumulado de dezembro (ou do último mês
    # disponível) é o que se diferencia contra o ano anterior para obter o fluxo anual.
    assert iep["COMPETENCIA"].str.fullmatch(r"\d{4}-\d{2}").all(), \
        "competência do IEP fora de AAAA-MM — a ordenação textual deixaria de ser cronológica"
    iep_ordenado = iep.sort_values(["CODIGO_OPERADORA", "ano", "COMPETENCIA"])
    ultima_do_ano = iep_ordenado.groupby(["CODIGO_OPERADORA", "ano"], observed=True).tail(1)

    ultima_do_ano = ultima_do_ano.sort_values(["CODIGO_OPERADORA", "ano"])
    grupo = ultima_do_ano.groupby("CODIGO_OPERADORA", observed=True)
    ultima_do_ano["fluxo_cobrado"] = grupo["VALOR_COBRADO_ACUMULADO"].diff()
    ultima_do_ano["fluxo_pago"] = grupo["VALOR_PAGO_ACUMULADO"].diff()

    quebras_brutas = int((ultima_do_ano["fluxo_cobrado"] < 0).sum())
    # Quebra de monotonicidade já foi contada e marcada na I1 (ADR-005). Aqui, ao construir
    # o fluxo, a política é aplicada: diferença negativa vira zero — "sem acréscimo neste
    # ano" —, nunca um fluxo negativo espúrio. A contagem de quantas vezes isso ocorreu é
    # publicada, não escondida.
    ultima_do_ano["fluxo_cobrado_clipado"] = ultima_do_ano["fluxo_cobrado"].clip(lower=0)
    ultima_do_ano["fluxo_pago_clipado"] = ultima_do_ano["fluxo_pago"].clip(lower=0)

    resultado = ultima_do_ano[[
        "CODIGO_OPERADORA", "ano", "fluxo_cobrado_clipado", "fluxo_pago_clipado",
        "INDICE_ADIMPLENCIA",
    ]].rename(columns={"CODIGO_OPERADORA": "REGISTRO_OPERADORA",
                        "fluxo_cobrado_clipado": "fluxo_cobrado",
                        "fluxo_pago_clipado": "fluxo_pago"})
    resultado.attrs["quebras_clipadas"] = quebras_brutas
    return resultado


def main() -> int:
    with Execucao("i2_integracao") as execucao:
        for caminho in [CONFORMADO / "ressarcimento" / "gru.parquet",
                         CONFORMADO / "diops" / "demonstracoes.parquet",
                         CONFORMADO / "iep" / "indice.parquet"]:
            execucao.entrada(caminho)

        numerador = numerador_ressarcimento()
        receita = receita_diops()
        fluxo = fluxo_iep()

        INTEGRADO.mkdir(parents=True, exist_ok=True)
        numerador.to_parquet(INTEGRADO / "numerador_ressarcimento.parquet", index=False)
        receita.to_parquet(INTEGRADO / "receita_diops.parquet", index=False)
        fluxo.to_parquet(INTEGRADO / "fluxo_iep.parquet", index=False)
        for nome in ["numerador_ressarcimento.parquet", "receita_diops.parquet", "fluxo_iep.parquet"]:
            execucao.saida(INTEGRADO / nome)

        niveis = receita["nivel_receita"].value_counts().to_dict()
        execucao.evento("numerador construído", operadora_anos=int(len(numerador)))
        execucao.evento("receita construída", operadora_anos=int(len(receita)), niveis_usados=niveis)
        execucao.evento("fluxo construído", operadora_anos=int(len(fluxo)),
                         quebras_clipadas=int(fluxo.attrs["quebras_clipadas"]))
        print(f"[integrar] numerador: {len(numerador)} operadora-anos")
        print(f"[integrar] receita: {len(receita)} operadora-anos, níveis: {niveis}")
        print(f"[integrar] fluxo: {len(fluxo)} operadora-anos, "
              f"{fluxo.attrs['quebras_clipadas']} quebras clipadas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
