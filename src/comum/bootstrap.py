"""Incerteza por bootstrap agrupado na operadora — ADR-006.

A mesma operadora aparece em até cinco anos do painel; qualquer método que suponha
observações independentes subestima a incerteza. Aqui **reamostram-se operadoras
inteiras**, com todos os seus anos, nunca linhas soltas. Os cortes de quintil são
**recalculados dentro de cada réplica** — fixá-los na amostra completa trataria como
conhecida uma quantidade que também é estimada.

Sem dependência de `scipy`: o projeto não a lista em `requisitos.txt`, e um bootstrap por
reamostragem é simples o bastante para não precisar dela.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def cortar_em_faixas(valores: np.ndarray, faixas: int) -> np.ndarray:
    """Índice de faixa (0..faixas-1) por quantil, recalculado a cada chamada — é o que
    torna os cortes parte da reamostragem, não uma constante fixada de fora.

    Convenção de borda: intervalos fechados à esquerda, `[corte_k, corte_k+1)`. O
    `pandas.qcut`, usado nas tabelas descritivas, fecha à direita. As duas convenções só
    divergem quando um valor coincide exatamente com um corte — o que não ocorre na
    amostra completa do painel (conferido em `verificacao/dados/contratos.py`) e ocorre
    dentro das réplicas, onde a reamostragem duplica linhas."""
    quantis = np.quantile(valores, np.linspace(0, 1, faixas + 1))
    quantis[0] -= 1e-9  # inclui o mínimo na primeira faixa
    quantis[-1] += 1e-9
    return np.clip(np.searchsorted(quantis, valores, side="right") - 1, 0, faixas - 1)


def bootstrap_gradiente(
    grupo: np.ndarray,      # identificador da operadora, um valor por linha
    metrica: np.ndarray,    # o que corta em faixas (ex.: carga), um valor por linha
    alvo: np.ndarray,       # binário 0/1, um valor por linha
    faixas: int,
    replicas: int,
    semente: int,
    nivel: float = 0.95,
) -> dict:
    """Devolve, para cada faixa, a taxa observada e o intervalo por bootstrap; e para a
    razão entre a faixa mais alta e a mais baixa, o valor observado e o intervalo — o
    próprio ADR-006 exige o mesmo método para os dois, porque razão não é proporção."""
    n = len(grupo)
    assert n == len(metrica) == len(alvo), "grupo, métrica e alvo precisam ter o mesmo tamanho"

    grupos_unicos, indice_grupo = np.unique(grupo, return_inverse=True)
    g = len(grupos_unicos)
    indices_por_grupo = [np.flatnonzero(indice_grupo == i) for i in range(g)]

    faixa_pontual = cortar_em_faixas(metrica, faixas)
    taxa_pontual = np.array([alvo[faixa_pontual == f].mean() if (faixa_pontual == f).any()
                              else np.nan for f in range(faixas)])
    n_pontual = np.array([(faixa_pontual == f).sum() for f in range(faixas)])
    razao_pontual = taxa_pontual[-1] / taxa_pontual[0] if taxa_pontual[0] else np.nan

    rng = np.random.default_rng(semente)
    taxas_replicas = np.full((replicas, faixas), np.nan)
    razoes_replicas = np.full(replicas, np.nan)

    for r in range(replicas):
        amostra_grupos = rng.integers(0, g, size=g)
        idx = np.concatenate([indices_por_grupo[i] for i in amostra_grupos])
        m_r, a_r = metrica[idx], alvo[idx]
        faixa_r = cortar_em_faixas(m_r, faixas)
        for f in range(faixas):
            mascara = faixa_r == f
            if mascara.any():
                taxas_replicas[r, f] = a_r[mascara].mean()
        base, topo = taxas_replicas[r, 0], taxas_replicas[r, -1]
        if np.isnan(base) or np.isnan(topo):
            continue
        if base > 0:
            razoes_replicas[r] = topo / base
        elif topo > 0:
            # Faixa de base sem nenhum evento: a razão é infinita. Descartar a réplica
            # cortaria justamente a cauda de cima e estreitaria o intervalo.
            razoes_replicas[r] = np.inf

    alfa = (1 - nivel) / 2
    ic_taxas = np.nanpercentile(taxas_replicas, [alfa * 100, (1 - alfa) * 100], axis=0)
    validas = ~np.isnan(razoes_replicas)   # só fica de fora a réplica 0/0
    razoes_validas = razoes_replicas[validas]
    if not validas.any():
        ic_razao = (np.nan, np.nan)
    elif np.isinf(razoes_validas).any():
        # Com razões infinitas, o percentil por interpolação faz "infinito menos infinito"
        # e devolve indefinido. Aqui o limite é um elemento da própria amostra: o de baixo
        # arredondado para baixo, o de cima para cima.
        ic_razao = (np.percentile(razoes_validas, alfa * 100, method="lower"),
                    np.percentile(razoes_validas, (1 - alfa) * 100, method="higher"))
    else:
        ic_razao = np.percentile(razoes_validas, [alfa * 100, (1 - alfa) * 100])

    return {
        "faixas": [
            {"faixa": f, "n": int(n_pontual[f]), "taxa": float(taxa_pontual[f]),
             "ic_baixo": float(ic_taxas[0, f]), "ic_alto": float(ic_taxas[1, f])}
            for f in range(faixas)
        ],
        "razao_extremos": float(razao_pontual),
        "razao_ic_baixo": float(ic_razao[0]), "razao_ic_alto": float(ic_razao[1]),
        "replicas": replicas, "replicas_validas_na_razao": int(validas.sum()),
        "replicas_com_base_zero": int(np.isinf(razoes_replicas).sum()),
        "nivel": nivel,
    }


def razao_observado_ruido(n_por_celula: np.ndarray, taxa_por_celula: np.ndarray,
                           massa_minima: int = 0) -> dict:
    """"A dispersão observada entre as células dividida pela dispersão que o próprio
    tamanho de cada célula produziria por acaso" (ADR-006). A fórmula é a mesma da
    medição preliminar da fase de seleção (`docs/07-selecao-do-problema.md` §6), para
    que os números sejam comparáveis com a linha de base: desvio-padrão populacional
    das taxas por célula (cada célula pesa igual, não pelo seu tamanho) sobre a raiz da
    média do ruído binomial que cada tamanho de célula produziria — desvio-padrão sobre
    desvio-padrão, nunca variância sobre variância, nunca ponderado por `n`. Junto, η²
    (soma de quadrados entre células sobre a total): a fração da variância do desfecho
    atribuível ao fator, para comparar fatores concorrentes na mesma escala.

    Células abaixo de `massa_minima` saem do cálculo — regra de célula pequena do
    ADR-006, com o limiar de `config/parametros.yml`."""
    mascara = ~np.isnan(taxa_por_celula) & (n_por_celula >= massa_minima) & (n_por_celula > 0)
    n, p = n_por_celula[mascara].astype(float), taxa_por_celula[mascara]
    if len(p) < 2:
        return {"razao_observado_ruido": float("nan"), "eta_quadrado": float("nan"),
                "celulas_usadas": int(mascara.sum()), "celulas_descartadas": int((~mascara).sum())}
    N = n.sum()
    p_geral = (n * p).sum() / N

    dp_observado = float(np.std(p))  # populacional, não amostral — pstdev, não stdev
    ruido = float(np.sqrt(np.mean(p_geral * (1 - p_geral) / n)))
    razao = dp_observado / ruido if ruido > 0 else float("nan")

    dispersao_observada = (n * (p - p_geral) ** 2).sum()
    eta2 = dispersao_observada / (N * p_geral * (1 - p_geral)) if p_geral not in (0, 1) else float("nan")

    return {"razao_observado_ruido": float(razao), "eta_quadrado": float(eta2),
            "celulas_usadas": int(mascara.sum()), "celulas_descartadas": int((~mascara).sum())}
