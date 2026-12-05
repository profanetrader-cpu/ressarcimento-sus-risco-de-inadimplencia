"""Avaliação dos critérios de fracasso — I3/G4. Fixados no plano (`00-plano-de-projeto.md`
§1) e em `config/parametros.yml` antes da medição com incerteza. O veredito é registrado
**mesmo quando a hipótese se confirma** (RQ14).

A hipótese cai se qualquer um ocorrer:

1. O gradiente entre quintis extremos de carga fica abaixo de `gradiente_minimo` — em
   qualquer um dos dois estimandos (plano §1: "o critério de fracasso é avaliado nos dois").
2. O limite inferior do intervalo cai abaixo de `limite_inferior_minimo`.
3. O porte apresenta razão observado/ruído igual ou superior à da carga.
4. O efeito inverte de sinal em qualquer estrato acima da massa mínima.

Tabela de entrada ausente ou estimando faltando **derruba a avaliação**: critério que não
pôde ser medido não passa por omissão. A tabela publicada diz quantos estratos foram de
fato testados — "nenhuma inversão" em 11 estratos não é o mesmo que em 35.
"""
from __future__ import annotations

import pandas as pd

from src.comum.config import TABELAS, parametros
from src.comum.registro import Execucao

TABELA_EFEITO = TABELAS / "efeito-carga-vs-porte.csv"
TABELAS_ESTRATIFICACAO = {
    "modalidade": TABELAS / "estratificacao-modalidade.csv",
    "porte": TABELAS / "estratificacao-porte.csv",
    "UF": TABELAS / "estratificacao-uf.csv",
}
TABELA_SAIDA = TABELAS / "criterios-de-fracasso.csv"


def _unico(efeito: pd.DataFrame, estimando: str, coluna: str) -> float:
    sub = efeito.loc[efeito["estimando"] == estimando, coluna]
    if sub.empty:
        raise SystemExit(f"criterios_de_fracasso: estimando '{estimando}' ausente de "
                         f"{TABELA_EFEITO.name} — critério não medido não passa por omissão.")
    return float(sub.iloc[0])


def avaliar() -> tuple:
    p = parametros()["criterios_de_fracasso"]
    gradiente_minimo = p["gradiente_minimo"]
    limite_inferior_minimo = p["limite_inferior_minimo"]

    efeito = pd.read_csv(TABELA_EFEITO)
    linhas = []
    for estimando in ["carga_coorte_inteira", "carga_sobreviventes"]:
        razao = _unico(efeito, estimando, "razao_extremos")
        ic_baixo = _unico(efeito, estimando, "razao_ic_baixo")
        linhas.append({"criterio": f"gradiente >= {gradiente_minimo} ({estimando})",
                       "valor_medido": razao, "limiar": gradiente_minimo,
                       "passou": bool(razao >= gradiente_minimo), "detalhe": ""})
        linhas.append({"criterio": f"limite inferior do IC >= {limite_inferior_minimo} ({estimando})",
                       "valor_medido": ic_baixo, "limiar": limite_inferior_minimo,
                       "passou": bool(ic_baixo >= limite_inferior_minimo), "detalhe": ""})

    carga_ruido = _unico(efeito, "carga_coorte_inteira", "razao_observado_ruido")
    porte_ruido = _unico(efeito, "porte_coorte_inteira", "razao_observado_ruido")
    linhas.append({"criterio": "razão observado/ruído da carga > a do porte",
                   "valor_medido": carga_ruido, "limiar": porte_ruido,
                   "passou": bool(carga_ruido > porte_ruido), "detalhe": ""})

    inversoes, testados, partes = [], 0, []
    for nome, caminho in TABELAS_ESTRATIFICACAO.items():
        if not caminho.exists():
            raise SystemExit(f"criterios_de_fracasso: {caminho.name} ausente — rode "
                             "'estratificacao' antes; estrato não testado não passa por omissão.")
        t = pd.read_csv(caminho)
        com_massa = t[t["massa_suficiente"] == True]  # noqa: E712
        testados += len(com_massa)
        partes.append(f"{len(com_massa)} de {len(t)} em {nome}")
        inversoes.extend(com_massa[com_massa["sinal_invertido"] == True].to_dict("records"))  # noqa: E712
    linhas.append({"criterio": "nenhuma inversão de sinal em estrato com massa suficiente",
                   "valor_medido": len(inversoes), "limiar": 0,
                   "passou": bool(len(inversoes) == 0),
                   "detalhe": f"{testados} estratos testados: " + "; ".join(partes)})
    return pd.DataFrame(linhas), inversoes


def main() -> int:
    with Execucao("i3_criterios_de_fracasso") as execucao:
        execucao.entrada(TABELA_EFEITO)
        for caminho in TABELAS_ESTRATIFICACAO.values():
            execucao.entrada(caminho)
        tabela, inversoes = avaliar()
        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)
        veredito = "HIPÓTESE SOBREVIVE" if tabela["passou"].all() else "HIPÓTESE CAI"
        execucao.evento("critérios de fracasso avaliados", veredito=veredito,
                         passaram=int(tabela["passou"].sum()), total=len(tabela))
        print(tabela.to_string(index=False))
        if inversoes:
            print(f"\n[criterios] estratos com sinal invertido e massa suficiente: {inversoes}")
        print(f"\n[criterios] VEREDITO: {veredito} — "
              f"{int(tabela['passou'].sum())}/{len(tabela)} critérios passaram")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
