"""Confronto com a linha de base preliminar — I3/G4 (plano §1, `07-selecao-do-problema.md` §6).

**É confronto com linha de base, não verificação independente, e está declarado como tal**
(exigência textual do plano): os números abaixo, à direita, foram registrados na fase de
seleção **antes** desta reconstrução existir. A divergência é publicada mesmo que pequena.
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import TABELAS
from src.comum.registro import Execucao

TABELA_EFEITO = TABELAS / "efeito-carga-vs-porte.csv"
TABELA_SAIDA = TABELAS / "confronto-linha-base.csv"

# Registrados em docs/07-selecao-do-problema.md §6, datado da fase de seleção — não
# recalculados aqui, são o dado fixo contra o qual se confronta.
LINHA_DE_BASE = {
    "c1_pct_coorte_inteira": 6.3,
    "c5_pct_coorte_inteira": 35.8,
    "razao_coorte_inteira": 5.67,
    "razao_sobreviventes": 3.73,
}


def confrontar() -> pd.DataFrame:
    tabela = pd.read_csv(TABELA_EFEITO)

    coorte = tabela[tabela["estimando"] == "carga_coorte_inteira"].sort_values("faixa")
    sobrev = tabela[tabela["estimando"] == "carga_sobreviventes"]

    c1_medido = coorte.iloc[0]["taxa"] * 100
    c5_medido = coorte.iloc[-1]["taxa"] * 100
    razao_coorte_medida = coorte.iloc[0]["razao_extremos"]
    razao_sobrev_medida = sobrev.iloc[0]["razao_extremos"] if not sobrev.empty else float("nan")

    linhas = [
        {"quantidade": "C1 (%), coorte inteira", "medido": c1_medido,
         "linha_de_base": LINHA_DE_BASE["c1_pct_coorte_inteira"]},
        {"quantidade": "C5 (%), coorte inteira", "medido": c5_medido,
         "linha_de_base": LINHA_DE_BASE["c5_pct_coorte_inteira"]},
        {"quantidade": "Razão C5/C1, coorte inteira", "medido": razao_coorte_medida,
         "linha_de_base": LINHA_DE_BASE["razao_coorte_inteira"]},
        {"quantidade": "Razão C5/C1, sobreviventes 2025", "medido": razao_sobrev_medida,
         "linha_de_base": LINHA_DE_BASE["razao_sobreviventes"]},
    ]
    resultado = pd.DataFrame(linhas)
    # Diferenças calculadas sobre o valor medido inteiro e só então arredondadas — a linha
    # de base é que foi registrada com poucas casas, não a medição.
    resultado["diferenca_absoluta"] = (resultado["medido"] - resultado["linha_de_base"]).round(4)
    resultado["diferenca_pct"] = ((resultado["medido"] - resultado["linha_de_base"])
                                   / resultado["linha_de_base"] * 100).round(2)
    resultado["medido"] = resultado["medido"].round(4)
    return resultado


def main() -> int:
    with Execucao("i3_confronto_linha_base") as execucao:
        execucao.entrada(TABELA_EFEITO)
        tabela = confrontar()
        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)
        execucao.evento("confronto com a linha de base", linhas=len(tabela))
        print(tabela.to_string(index=False))
        print(f"[confronto] {TABELA_SAIDA.name} — confronto com a linha de base, não verificação "
              f"independente: mesma fonte e mesmas definições, coletas em datas diferentes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
