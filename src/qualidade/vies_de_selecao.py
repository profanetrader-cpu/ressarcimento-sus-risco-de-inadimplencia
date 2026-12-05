"""Ataque 2 — efeito de seleção publicado como faixa. I4/G5 (plano §1, ADR-004 riscos R3).

Quatro recortes da mesma pergunta — "qual gradiente uma fila de cobrança veria?" —,
cada um pressupondo uma coisa diferente sobre o que fazer com operadoras que somem do
painel entre 2015–2019 e 2025. Nenhum é o número "certo"; a faixa entre eles **é** o
resultado, porque ela mede o quanto a resposta muda conforme a suposição.

| Recorte | Pressupõe |
|---|---|
| Coorte inteira | Nenhuma correção — a associação histórica, sem ajuste de sobrevivência |
| Sobreviventes (`gru.parquet`, ano de referência de `config/parametros.yml`) | O uso operacional certo é medir só quem ainda gera cobrança — mas condiciona numa variável posterior ao desfecho |
| Não canceladas no cadastro da ANS | Status administrativo é o proxy certo de "ainda no mercado" — mais permissivo que sobrevivência de cobrança |
| Só as que saíram do painel | O oposto do uso operacional: mede o gradiente exatamente na população que a régua "perderia" |

As definições dos recortes são as da medição preliminar da fase de seleção
(`docs/07-selecao-do-problema.md` §6) — mesma lógica do G4 para o segundo estimando: uma
definição diferente da que produziu a linha de base tornaria o confronto sem sentido.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.comum.config import ANALITICO, CONFORMADO, TABELAS, parametros
from src.comum.registro import Execucao

PAINEL_MADURO_COM_CARGA = ANALITICO / "painel-maduro" / "painel-maduro-com-carga.parquet"
GRU_COMPLETA = CONFORMADO / "ressarcimento" / "gru.parquet"
CADASTRO_CANCELADAS = CONFORMADO / "cadastro" / "canceladas.parquet"
TABELA_SAIDA = TABELAS / "vies-de-selecao-faixa.csv"


def _gradiente_ponto(df: pd.DataFrame, faixas: int) -> tuple[float, int]:
    faixa = pd.qcut(df["carga"], faixas, labels=[f"C{i+1}" for i in range(faixas)],
                     duplicates="drop")
    taxas = df.groupby(faixa, observed=True)["tem_divida_ativa"].mean()
    if len(taxas) < faixas or taxas.iloc[0] == 0:
        return float("nan"), len(df)
    return float(taxas.iloc[-1] / taxas.iloc[0]), len(df)


def main() -> int:
    with Execucao("i4_vies_de_selecao") as execucao:
        execucao.entrada(PAINEL_MADURO_COM_CARGA)
        execucao.entrada(GRU_COMPLETA)
        execucao.entrada(CADASTRO_CANCELADAS)
        p = parametros()
        faixas = p["metrica"]["faixas"]
        ano_de_referencia = p["sobrevivencia"]["ano_de_referencia"]

        painel = pd.read_parquet(PAINEL_MADURO_COM_CARGA)
        painel["tem_divida_ativa"] = painel["n_divida_ativa"] > 0

        gru = pd.read_parquet(GRU_COMPLETA, columns=["REGISTRO_OPERADORA", "COMPETENCIA"])
        gru["ano"] = gru["COMPETENCIA"].str.slice(0, 4).astype(int)
        sobreviventes = set(gru.loc[gru["ano"] == ano_de_referencia, "REGISTRO_OPERADORA"])
        assert sobreviventes, f"nenhuma operadora com cobrança em {ano_de_referencia}"

        canceladas = pd.read_parquet(CADASTRO_CANCELADAS, columns=["REGISTRO_OPERADORA"])
        canceladas_set = set(canceladas["REGISTRO_OPERADORA"])
        assert canceladas_set, "cadastro de canceladas vazio — lado vazio é erro, não zero"

        recortes = {
            "coorte_inteira": painel,
            f"sobreviventes_{ano_de_referencia}": painel[painel["REGISTRO_OPERADORA"].isin(sobreviventes)],
            "nao_canceladas_ans": painel[~painel["REGISTRO_OPERADORA"].isin(canceladas_set)],
            f"saiu_do_painel_{ano_de_referencia}": painel[~painel["REGISTRO_OPERADORA"].isin(sobreviventes)],
        }

        linhas = []
        for rotulo, sub in recortes.items():
            razao, n = _gradiente_ponto(sub, faixas)
            linhas.append({"recorte": rotulo, "n_operadora_anos": n,
                            "operadoras_distintas": sub["REGISTRO_OPERADORA"].nunique(),
                            "razao_c5_c1": round(razao, 3) if not np.isnan(razao) else None})

        tabela = pd.DataFrame(linhas)
        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)

        razoes_validas = tabela["razao_c5_c1"].dropna()
        execucao.evento("faixa de viés de seleção calculada", recortes=len(tabela),
                         faixa_min=round(float(razoes_validas.min()), 3),
                         faixa_max=round(float(razoes_validas.max()), 3))
        print(tabela.to_string(index=False))
        print(f"\n[vies_de_selecao] faixa do gradiente entre os quatro recortes: "
              f"[{razoes_validas.min():.2f}×, {razoes_validas.max():.2f}×]")
        print(f"[vies_de_selecao] {TABELA_SAIDA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
