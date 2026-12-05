"""Conversão de tipo para os formatos que a ANS usa nos CSVs brutos: decimal com vírgula,
três notações de data (DD/MM/AAAA, AAAA-MM-DD e AAAA/MM/DD, que no DIOPS variam de um
trimestre para o outro) e quatro notações de competência no IEP. Nunca supõe o formato
pelo nome ou pelo ano do arquivo — decide pelo que observa na própria coluna, e recusa o
que não reconhece.

As conversões usam `errors="coerce"`: o que não converte vira nulo em vez de derrubar a
execução. Isso só é aceitável porque quem chama **conta** o que foi coagido
(`coagidos_para_nulo`) e publica a contagem — coerção sem contagem é falha silenciosa.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

# (padrão da primeira amostra, formato para a coluna inteira)
_FORMATOS_DE_DATA = [
    (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
    (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "%Y-%m-%d"),
    (re.compile(r"^\d{4}/\d{2}/\d{2}$"), "%Y/%m/%d"),
]


def decimal_virgula_para_float(serie: pd.Series) -> pd.Series:
    """"18271917,20" -> 18271917.20, e também "12.134.038,85" -> 12134038.85. Preserva
    nulo.

    A convenção é decidida **por coluna, no arquivo em que ela está**: se algum valor
    traz ponto e vírgula juntos, o ponto é separador de milhar naquele arquivo e é
    removido antes da troca da vírgula. A primeira versão supunha que a fonte nunca usa
    separador de milhar — e um arquivo inteiro do IEP (o de 2014) usa: 8.390 valores
    viravam nulo sem erro nenhum, até a contagem de coerções existir."""
    if pd.api.types.is_numeric_dtype(serie):
        return serie.astype(float)
    texto = serie.astype(str).str.strip()
    if (texto.str.contains(",", regex=False) & texto.str.contains(".", regex=False)).any():
        texto = texto.str.replace(".", "", regex=False)
    return pd.to_numeric(texto.str.replace(",", ".", regex=False), errors="coerce")


def data_flex_para_iso(serie: pd.Series) -> pd.Series:
    """Detecta o formato pela primeira amostra não nula e converte a coluna inteira com
    esse formato — nunca `pd.to_datetime` sem formato, que adivinha linha a linha e pode
    trocar dia e mês em silêncio. Formato que não é um dos três conhecidos **derruba a
    execução**: uma notação nova é assunto para quem mantém o pipeline, não para um
    palpite do analisador de datas. Quem chama conta o que virou nulo."""
    amostra = serie.dropna().astype(str).str.strip()
    amostra = amostra[amostra != ""]
    if amostra.empty:
        return pd.to_datetime(serie, errors="coerce")
    primeiro = amostra.iloc[0]
    for padrao, formato in _FORMATOS_DE_DATA:
        if padrao.match(primeiro):
            return pd.to_datetime(serie, format=formato, errors="coerce")
    raise ValueError(f"formato de data não reconhecido na coluna '{serie.name}': {primeiro!r}")


def percentual_para_float(serie: pd.Series) -> pd.Series:
    """"84,70%" ou "84.70%" -> 0.8470. Nulo permanece nulo. "Inf%" — divisão por zero já
    na origem — vira nulo, e entra na contagem de coagidos de quem chama: um índice
    infinito não é um índice."""
    convertido = pd.to_numeric(
        serie.astype(str).str.strip().str.rstrip("%").str.replace(",", ".", regex=False),
        errors="coerce",
    ) / 100.0
    return convertido.where(np.isfinite(convertido))


def competencia_normalizada(serie: pd.Series) -> pd.Series:
    """Competência em `AAAA-MM`, qualquer que seja a notação de origem — o IEP usa quatro
    ("2014/07", "2015//04", "201601", "2021-08"). Só os dígitos são aproveitados; o que
    não tiver exatamente seis dígitos com mês entre 01 e 12 derruba a execução.

    Normalizar aqui é o que faz a ordenação textual coincidir com a cronológica. Sem
    isso, "2015--04" ordena antes de "2015-01" e "201601" depois de "2016-12", e toda
    conta sobre a série acumulada (diferença entre competências, última competência do
    ano) sai errada sem levantar erro."""
    digitos = serie.str.replace(r"\D", "", regex=True)
    invalido = serie.notna() & ~digitos.str.fullmatch(r"\d{4}(0[1-9]|1[0-2])", na=False)
    if invalido.any():
        raise ValueError("competência fora do padrão: "
                         f"{sorted(serie[invalido].unique())[:5]}")
    return (digitos.str.slice(0, 4) + "-" + digitos.str.slice(4, 6)).where(serie.notna())


def registro_ans_normalizado(serie: pd.Series) -> pd.Series:
    """Preenchimento à esquerda para seis dígitos — a chave de junção de todo o
    projeto (ADR-004). Sem isso o mesmo registro lido como número numa fonte e como texto
    com zeros à esquerda em outra vira duas operadoras diferentes por acidente.

    Nulo permanece nulo: convertido para texto ele viraria a chave fictícia "000nan",
    que juntaria com qualquer outro registro nulo como se fosse uma operadora."""
    normalizado = serie.astype(str).str.strip().str.replace(r"\.0$", "", regex=True).str.zfill(6)
    return normalizado.where(serie.notna())


def coagidos_para_nulo(antes: pd.Series, depois: pd.Series) -> int:
    """Quantos valores eram não nulos antes da conversão e ficaram nulos depois — o
    que `errors="coerce"` engoliu. Zero é o esperado; qualquer outro número é publicado."""
    return int((antes.notna() & depois.isna()).sum())
