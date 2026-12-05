"""Perfil de qualidade por coluna — RE3, publicado depois da conformação (I1).

"Campo preenchido não é campo com valor": a sentinela textual "ND" já inflou cobertura de
84–89% reais para ~100% aparentes numa fase anterior. Aqui a nulidade é contada depois da
conformação, que já tratou "ND" e string vazia como nulo na leitura (`comum.tipos`,
`transformacao.conformar`) — o perfil relata a cobertura real, não a aparente.

Lê **uma coluna por vez** (o Parquet é colunar: projetar uma coluna não exige abrir as
outras), para que perfilar 10,5 milhões de atendimentos ou 30 milhões de lançamentos
caiba em memória de máquina comum.
"""
from __future__ import annotations

import pandas as pd
import pyarrow.parquet as pq

from src.comum.config import CONFORMADO, TABELAS
from src.comum.registro import Execucao

TABELAS_CONFORMADAS = {
    "ressarcimento.atendimentos": CONFORMADO / "ressarcimento" / "atendimentos.parquet",
    "ressarcimento.gru": CONFORMADO / "ressarcimento" / "gru.parquet",
    "diops.demonstracoes": CONFORMADO / "diops" / "demonstracoes.parquet",
    "iep.indice": CONFORMADO / "iep" / "indice.parquet",
    "cadastro.ativas": CONFORMADO / "cadastro" / "ativas.parquet",
    "cadastro.canceladas": CONFORMADO / "cadastro" / "canceladas.parquet",
}
TABELA_SAIDA = TABELAS / "perfil-qualidade.csv"


def perfilar_coluna(serie: pd.Series) -> dict:
    n = len(serie)
    nulos = int(serie.isna().sum())
    linha = {
        "linhas": n,
        "nulos": nulos,
        "cobertura_pct": round((n - nulos) / n * 100, 2) if n else 0.0,
        "distintos": int(serie.nunique(dropna=True)),
        "tipo": str(serie.dtype),
    }
    if pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie):
        nao_nulo = serie.dropna()
        if not nao_nulo.empty:
            linha.update(minimo=float(nao_nulo.min()), mediana=float(nao_nulo.median()),
                         maximo=float(nao_nulo.max()))
    elif pd.api.types.is_datetime64_any_dtype(serie):
        nao_nulo = serie.dropna()
        if not nao_nulo.empty:
            linha.update(minimo=str(nao_nulo.min()), maximo=str(nao_nulo.max()))
    return linha


def perfilar_tabela(nome: str, caminho) -> list[dict]:
    linhas = []
    for coluna in pq.read_schema(caminho).names:
        serie = pd.read_parquet(caminho, columns=[coluna])[coluna]
        registro = {"tabela": nome, "coluna": coluna}
        registro.update(perfilar_coluna(serie))
        linhas.append(registro)
    return linhas


def main() -> int:
    with Execucao("i1_perfil_qualidade") as execucao:
        todas_linhas = []
        for nome, caminho in TABELAS_CONFORMADAS.items():
            if not caminho.exists():
                print(f"[perfil] AVISO: {nome} ausente — pulado ({caminho})")
                continue
            execucao.entrada(caminho)
            linhas = perfilar_tabela(nome, caminho)
            todas_linhas.extend(linhas)
            print(f"[perfil] {nome}: {len(linhas)} colunas perfiladas")

        tabela = pd.DataFrame(todas_linhas)
        TABELA_SAIDA.parent.mkdir(parents=True, exist_ok=True)
        tabela.to_csv(TABELA_SAIDA, index=False)
        execucao.saida(TABELA_SAIDA)
        execucao.evento("perfil de qualidade publicado", colunas=len(todas_linhas))
        print(f"[perfil] relatorios/tabelas/{TABELA_SAIDA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
