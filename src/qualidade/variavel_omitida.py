"""Ataque 3 — busca de variável omitida. I4/G5 (ADR-004: "o risco principal está no
denominador... carga alta pode ser sintoma do mesmo colapso que causa o não pagamento").

Duas candidatas testáveis com o dado que este projeto já tem (DIOPS + o próprio painel),
as mesmas da medição preliminar da fase de seleção (`docs/07-selecao-do-problema.md`):

1. **Insolvência geral** — margem operacional e endividamento, do DIOPS (contas 1/21/23/3/4,
   estáveis nos 11 anos). Se a carga só capturasse "operadora afundando de qualquer jeito",
   ela desapareceria controlando por insolvência geral.
2. **Litigiosidade** — excluir toda GRU suspensa judicialmente (SCPJ) e reconferir o
   gradiente. Se o achado fosse sobre judicialização, e não sobre carga, o gradiente
   cairia perto de zero sem essas GRUs.

Uma terceira candidata — **perfil de uso do SUS pela carteira** — permanece **aberta**:
não há base pública no grão de operadora que permita testá-la (ADR-004, e nomeada aqui
por exigência do G5). Declará-la é o que a torna verificável por terceiro; testá-la
exigiria dado que este projeto, por decisão de escopo, não toca (base de beneficiários
com uso — restrição RT2).
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.comum.config import ANALITICO, CONFORMADO, TABELAS, parametros
from src.comum.desfechos import SITUACAO_SCPJ
from src.comum.registro import Execucao

PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
GRU_COMPLETA = CONFORMADO / "ressarcimento" / "gru.parquet"
DIOPS = CONFORMADO / "diops" / "demonstracoes.parquet"
TABELA_INSOLVENCIA = TABELAS / "variavel-omitida-insolvencia.csv"
TABELA_SCPJ = TABELAS / "variavel-omitida-scpj.csv"

# Conta 2 ("Passivo") inclui o patrimônio líquido e, por isso, iguala o ativo em quase
# toda operadora — não serve de endividamento. O exigível é circulante (21) + não circulante (23).
CONTAS = {"1": "ativo_total", "21": "passivo_circulante", "23": "passivo_nao_circulante",
          "3": "receitas_total", "4": "despesas_total"}


def _insolvencia_por_operadora_ano() -> pd.DataFrame:
    # Filtro empurrado para a leitura: só o 4º trimestre (que acumula o exercício) entra
    # em memória, em vez dos 30 milhões de lançamentos da série inteira.
    q4 = pd.read_parquet(DIOPS, columns=["REG_ANS", "ano", "trimestre",
                                           "CD_CONTA_CONTABIL", "VL_SALDO_FINAL"],
                         filters=[("trimestre", "==", 4)])
    assert not q4.empty, "DIOPS sem 4º trimestre — lado vazio é erro, não zero"
    q4["CD_CONTA_CONTABIL"] = q4["CD_CONTA_CONTABIL"].str.strip()

    largo = None
    for codigo, rotulo in CONTAS.items():
        fatia = (q4[q4["CD_CONTA_CONTABIL"] == codigo]
                 .groupby(["REG_ANS", "ano"], observed=True)["VL_SALDO_FINAL"]
                 .sum().rename(rotulo).reset_index())
        largo = fatia if largo is None else largo.merge(fatia, on=["REG_ANS", "ano"], how="outer")

    largo = largo.rename(columns={"REG_ANS": "REGISTRO_OPERADORA"})
    largo["margem_operacional"] = ((largo["receitas_total"] - largo["despesas_total"])
                                    / largo["receitas_total"])
    largo["endividamento"] = ((largo["passivo_circulante"].fillna(0)
                               + largo["passivo_nao_circulante"].fillna(0)) / largo["ativo_total"])
    return largo[["REGISTRO_OPERADORA", "ano", "margem_operacional", "endividamento"]]


def _controle(df: pd.DataFrame, coluna: str, faixas: int, massa_minima: int) -> dict:
    """Uma medida de insolvência geral como candidata a variável omitida: (1) ela anda
    junto com a carga? (2) ela sozinha discrimina o desfecho? (3) dentro de cada terço
    dela, o gradiente da carga sobrevive?"""
    correlacao = float(np.corrcoef(df[coluna], np.log(df["carga"]))[0, 1])

    faixa_controle = pd.qcut(df[coluna], faixas, duplicates="drop")
    taxas_controle = df.groupby(faixa_controle, observed=True)["tem_divida_ativa"].mean()
    razao_controle = (float(taxas_controle.iloc[-1] / taxas_controle.iloc[0])
                      if taxas_controle.iloc[0] else float("nan"))

    terco = pd.qcut(df[coluna], 3, labels=["baixa", "media", "alta"], duplicates="drop")
    linhas = []
    for nivel, sub in df.groupby(terco, observed=True):
        if len(sub) < faixas * massa_minima:
            continue
        faixa = pd.qcut(sub["carga"], faixas, duplicates="drop")
        taxas = sub.groupby(faixa, observed=True)["tem_divida_ativa"].mean()
        if len(taxas) >= 2 and taxas.iloc[0] > 0:
            linhas.append({"controle": coluna, "terco": nivel, "n": int(len(sub)),
                            "razao_carga_dentro_do_terco": round(float(taxas.iloc[-1] / taxas.iloc[0]), 2)})
    return {
        "correlacao_com_log_carga": round(correlacao, 4),
        "razao_q5_q1_do_proprio_controle": None if np.isnan(razao_controle) else round(razao_controle, 2),
        "razao_carga_dentro_de_cada_terco": linhas,
    }


def testar_insolvencia(faixas: int, massa_minima: int) -> dict:
    painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
    assert not painel.empty, "painel-maduro vazio — lado vazio é erro, não zero"
    painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0
    insolvencia = _insolvencia_por_operadora_ano()
    df = painel.merge(insolvencia, on=["REGISTRO_OPERADORA", "ano"], how="left",
                      validate="one_to_one")
    cobertura = df["margem_operacional"].notna().mean()
    df = df.dropna(subset=["margem_operacional", "endividamento"])
    df = df[np.isfinite(df["margem_operacional"]) & np.isfinite(df["endividamento"])]

    resultado = {
        "cobertura_diops_no_painel": round(float(cobertura), 4),
        "n_operadora_anos": int(len(df)),
        "margem_operacional": _controle(df, "margem_operacional", faixas, massa_minima),
        "endividamento": _controle(df, "endividamento", faixas, massa_minima),
    }
    TABELA_INSOLVENCIA.with_suffix(".json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    pd.DataFrame(resultado["margem_operacional"]["razao_carga_dentro_de_cada_terco"]
                 + resultado["endividamento"]["razao_carga_dentro_de_cada_terco"]
                 ).to_csv(TABELA_INSOLVENCIA, index=False)
    return resultado


def testar_scpj(faixas: int, janela: tuple[int, int]) -> dict:
    gru = pd.read_parquet(GRU_COMPLETA, columns=["REGISTRO_OPERADORA", "COMPETENCIA",
                                                    "SITUACAO_GRU", "VALOR_ORIGINAL_GRU",
                                                    "DATA_DIVIDA_ATIVA"])
    gru["ano"] = gru["COMPETENCIA"].str.slice(0, 4).astype(int)
    maduro = gru[gru["ano"].between(*janela)]

    sem_scpj = maduro[maduro["SITUACAO_GRU"] != SITUACAO_SCPJ]

    def gradiente(g):
        p = (g.groupby(["REGISTRO_OPERADORA", "ano"], observed=True)
             .agg(cobrado_ano=("VALOR_ORIGINAL_GRU", "sum"),
                  n_divida_ativa=("DATA_DIVIDA_ATIVA", lambda s: s.notna().sum()),
                  n_gru=("VALOR_ORIGINAL_GRU", "count")).reset_index())
        return p

    p_com = gradiente(maduro)
    p_sem = gradiente(sem_scpj)

    receita = pd.read_parquet(ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet",
                               columns=["REGISTRO_OPERADORA", "ano", "receita_anual"])

    resultado = {}
    for rotulo, p in [("com_scpj", p_com), ("sem_scpj", p_sem)]:
        d = p.merge(receita, on=["REGISTRO_OPERADORA", "ano"], how="inner")
        d["carga"] = d["cobrado_ano"] / d["receita_anual"]
        d["tem_divida_ativa"] = d["n_divida_ativa"] > 0
        faixa = pd.qcut(d["carga"], faixas, duplicates="drop")
        taxas = d.groupby(faixa, observed=True)["tem_divida_ativa"].mean()
        resultado[rotulo] = {"n": int(len(d)),
                              "razao_c5_c1": round(float(taxas.iloc[-1] / taxas.iloc[0]), 3)
                              if taxas.iloc[0] else None}

    pd.DataFrame([{"recorte": rotulo, **v} for rotulo, v in resultado.items()]
                 ).to_csv(TABELA_SCPJ, index=False)
    return resultado


def main() -> int:
    with Execucao("i4_variavel_omitida") as execucao:
        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        execucao.entrada(DIOPS)
        execucao.entrada(GRU_COMPLETA)
        p = parametros()
        faixas = p["metrica"]["faixas"]
        massa_minima = p["metrica"]["massa_minima_celula"]
        janela = tuple(p["janelas"]["painel_maduro"])

        print("=== Candidata 1: insolvência geral (margem operacional e endividamento) ===")
        r1 = testar_insolvencia(faixas, massa_minima)
        execucao.saida(TABELA_INSOLVENCIA)
        execucao.saida(TABELA_INSOLVENCIA.with_suffix(".json"))
        print(f"cobertura DIOPS no painel-maduro: {r1['cobertura_diops_no_painel']:.2%}")
        for nome in ("margem_operacional", "endividamento"):
            c = r1[nome]
            print(f"{nome}: correlação com log(carga) = {c['correlacao_com_log_carga']}; "
                  f"razão Q5/Q1 do próprio controle = {c['razao_q5_q1_do_proprio_controle']}")
            for linha in c["razao_carga_dentro_de_cada_terco"]:
                print(f"  {linha}")

        print("\n=== Candidata 2: litigiosidade (SCPJ) ===")
        r2 = testar_scpj(faixas, janela)
        execucao.saida(TABELA_SCPJ)
        for rotulo, v in r2.items():
            print(f"  {rotulo}: n={v['n']}, razão C5/C1={v['razao_c5_c1']}")

        print("\n=== Candidata 3: perfil de uso do SUS pela carteira — ABERTA, não testável ===")
        print("Sem base pública no grão de operadora que permita testar; exigiria base de "
              "beneficiários com uso, fora do escopo declarado (RT2 do plano).")

        execucao.evento("busca de variável omitida concluída",
                         correlacao_margem_carga=r1["margem_operacional"]["correlacao_com_log_carga"],
                         correlacao_endividamento_carga=r1["endividamento"]["correlacao_com_log_carga"],
                         razao_com_scpj=r2["com_scpj"]["razao_c5_c1"],
                         razao_sem_scpj=r2["sem_scpj"]["razao_c5_c1"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
