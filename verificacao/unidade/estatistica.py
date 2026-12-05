"""Verificação de unidade do motor estatístico (`comum/bootstrap.py`) contra dado
sintético com efeito conhecido — a I0 já ensinou que "a verificação roda e não prova o
que se acredita provando" é o defeito mais caro. Aqui, o que se prova: com efeito real
forte, o intervalo da razão entre extremos exclui 1 e a razão observado/ruído fica bem
acima de 1; sem efeito nenhum, o intervalo inclui 1 e a razão fica baixa. Se o motor
estivesse quebrado — por exemplo, reamostrando linhas soltas em vez de operadoras
inteiras —, o teste sem efeito real tenderia a mostrar intervalo estreito demais e razão
inflada, porque ignoraria a dependência dentro da operadora.
"""
from __future__ import annotations

import numpy as np

from src.comum.bootstrap import bootstrap_gradiente, razao_observado_ruido

SEMENTE = 20260902


def _dado_sintetico_com_efeito(rng, n_operadoras=500, anos=3, p_min=0.05, p_amplitude=0.5):
    metrica_op = rng.uniform(0, 1, n_operadoras)
    grupo, metrica, alvo = [], [], []
    for i in range(n_operadoras):
        p = p_min + p_amplitude * metrica_op[i]
        for _ in range(anos):
            grupo.append(i)
            metrica.append(metrica_op[i])
            alvo.append(rng.random() < p)
    return np.array(grupo), np.array(metrica), np.array(alvo, dtype=float)


def _dado_sintetico_sem_efeito(rng, n_operadoras=500, anos=3, p=0.20):
    grupo, metrica, alvo = [], [], []
    for i in range(n_operadoras):
        for _ in range(anos):
            grupo.append(i)
            metrica.append(rng.uniform(0, 1))
            alvo.append(rng.random() < p)
    return np.array(grupo), np.array(metrica), np.array(alvo, dtype=float)


def v_bootstrap_detecta_efeito_conhecido():
    rng = np.random.default_rng(SEMENTE)
    grupo, metrica, alvo = _dado_sintetico_com_efeito(rng)
    r = bootstrap_gradiente(grupo, metrica, alvo, faixas=5, replicas=500, semente=SEMENTE)

    taxas = [f["taxa"] for f in r["faixas"]]
    assert taxas == sorted(taxas), "gradiente sintético com efeito monotônico saiu não monotônico"
    assert r["razao_ic_baixo"] > 1.0, (
        f"com efeito real forte, o IC da razão deveria excluir 1 — saiu "
        f"[{r['razao_ic_baixo']:.2f}, {r['razao_ic_alto']:.2f}]"
    )

    ruido = razao_observado_ruido(np.array([f["n"] for f in r["faixas"]]),
                                   np.array([f["taxa"] for f in r["faixas"]]))
    assert ruido["razao_observado_ruido"] > 3, \
        f"razão observado/ruído deveria ficar bem acima de 1, saiu {ruido['razao_observado_ruido']:.2f}"
    return (f"IC da razão exclui 1 ([{r['razao_ic_baixo']:.2f}, {r['razao_ic_alto']:.2f}]), "
            f"razão observado/ruído = {ruido['razao_observado_ruido']:.2f}")


def v_bootstrap_nao_inventa_efeito():
    rng = np.random.default_rng(SEMENTE + 1)
    grupo, metrica, alvo = _dado_sintetico_sem_efeito(rng)
    r = bootstrap_gradiente(grupo, metrica, alvo, faixas=5, replicas=500, semente=SEMENTE + 1)

    assert r["razao_ic_baixo"] < 1.0 < r["razao_ic_alto"], (
        f"sem efeito real, o IC da razão deveria incluir 1 — saiu "
        f"[{r['razao_ic_baixo']:.2f}, {r['razao_ic_alto']:.2f}] — motor pode estar "
        f"subestimando incerteza (ex.: reamostrando linha em vez de operadora)"
    )
    return f"IC da razão inclui 1, como esperado: [{r['razao_ic_baixo']:.2f}, {r['razao_ic_alto']:.2f}]"


def v_bootstrap_reamostra_operadora_inteira():
    """O que distingue reamostrar operadoras de reamostrar linhas: quando os anos de uma
    mesma operadora repetem o desfecho, o intervalo agrupado tem de sair mais largo que o
    de linhas soltas. Se o motor ignorasse o agrupamento, os dois sairiam iguais."""
    rng = np.random.default_rng(SEMENTE + 2)
    n_operadoras, anos = 120, 5
    desfecho_da_operadora = rng.random(n_operadoras) < 0.3
    grupo = np.repeat(np.arange(n_operadoras), anos)
    metrica = np.repeat(rng.uniform(0, 1, n_operadoras), anos) + rng.normal(0, 1e-6, n_operadoras * anos)
    alvo = np.repeat(desfecho_da_operadora, anos).astype(float)

    agrupado = bootstrap_gradiente(grupo, metrica, alvo, faixas=2, replicas=400, semente=SEMENTE)
    por_linha = bootstrap_gradiente(np.arange(len(grupo)), metrica, alvo, faixas=2, replicas=400,
                                    semente=SEMENTE)
    largura = lambda r: r["faixas"][0]["ic_alto"] - r["faixas"][0]["ic_baixo"]  # noqa: E731
    assert largura(agrupado) > 1.5 * largura(por_linha), (
        f"intervalo agrupado ({largura(agrupado):.3f}) não é mais largo que o por linha "
        f"({largura(por_linha):.3f}) — o agrupamento na operadora não está valendo")
    return (f"IC agrupado {largura(agrupado) / largura(por_linha):.1f}× mais largo que o de linhas "
            "soltas quando o desfecho se repete dentro da operadora")


def v_razao_observado_ruido_tem_a_formula_declarada():
    """Fixa a fórmula num caso de conta feita à mão: duas células de 100, taxas 10% e 30%.
    Desvio-padrão populacional das taxas = 0,10; ruído = raiz(0,2·0,8/100) = 0,04;
    razão = 2,5. η² = (100·0,01·2)/(200·0,16) = 0,0625."""
    r = razao_observado_ruido(np.array([100, 100]), np.array([0.10, 0.30]))
    assert abs(r["razao_observado_ruido"] - 2.5) < 1e-9, r
    assert abs(r["eta_quadrado"] - 0.0625) < 1e-9, r
    pequeno = razao_observado_ruido(np.array([100, 100, 5]), np.array([0.10, 0.30, 1.0]), massa_minima=10)
    assert pequeno["celulas_descartadas"] == 1 and abs(pequeno["razao_observado_ruido"] - 2.5) < 1e-9, \
        "célula abaixo da massa mínima deveria sair do cálculo"
    return "razão 2,5 e η² 0,0625 no caso de conta feita à mão; célula pequena descartada"


def v_base_zero_vira_razao_infinita():
    """Réplica cuja faixa de base não tem evento é razão infinita, não réplica descartada."""
    grupo = np.arange(40)
    metrica = np.arange(40, dtype=float)
    alvo = (metrica >= 30).astype(float)       # nenhum evento na metade de baixo
    r = bootstrap_gradiente(grupo, metrica, alvo, faixas=2, replicas=200, semente=SEMENTE)
    assert r["replicas_com_base_zero"] > 0 and np.isinf(r["razao_ic_alto"]), r
    return f"{r['replicas_com_base_zero']} de 200 réplicas com base zero contadas como razão infinita"


def v_conversoes_de_tipo():
    import pandas as pd
    from src.comum.tipos import (coagidos_para_nulo, competencia_normalizada, data_flex_para_iso,
                                  decimal_virgula_para_float, percentual_para_float,
                                  registro_ans_normalizado)
    s = pd.Series
    assert decimal_virgula_para_float(s(["18271917,20", None])).iloc[0] == 18271917.20
    assert decimal_virgula_para_float(s(["12.134.038,85", "31.090,84", "7,5"])).tolist() == \
        [12134038.85, 31090.84, 7.5], "separador de milhar não tratado"
    assert decimal_virgula_para_float(s(["100.00", "0.08"])).tolist() == [100.0, 0.08]
    lixo = s(["12,5", "abc"])
    assert coagidos_para_nulo(lixo, decimal_virgula_para_float(lixo)) == 1
    for texto in ("31/12/2019", "2019-12-31", "2019/12/31"):
        assert data_flex_para_iso(s([texto], name="DATA")).iloc[0] == pd.Timestamp("2019-12-31"), texto
    try:
        data_flex_para_iso(s(["31.12.2019"], name="DATA"))
        raise AssertionError("formato de data desconhecido deveria derrubar a execução")
    except ValueError:
        pass
    assert competencia_normalizada(s(["2014/07", "2015//04", "201601", "2021-08"])).tolist() == \
        ["2014-07", "2015-04", "2016-01", "2021-08"]
    indice = percentual_para_float(s(["84,70%", "100.00%", "Inf%"]))
    assert abs(indice.iloc[0] - 0.847) < 1e-12 and indice.iloc[1] == 1.0 and pd.isna(indice.iloc[2])
    chave = registro_ans_normalizado(s(["1234", " 123456 ", None]))
    assert chave.iloc[0] == "001234" and chave.iloc[1] == "123456" and pd.isna(chave.iloc[2]), \
        "registro nulo não pode virar chave fictícia"
    return "decimal (com e sem milhar), 3 formatos de data, 4 de competência, Inf% e chave nula"


def v_estados_da_gru():
    import pandas as pd
    from src.comum.desfechos import marcar_desfechos
    gru = pd.DataFrame({
        "COMPETENCIA": ["2017-03"] * 5,
        "SITUACAO_GRU": ["Pago", "Parcelado", "Parcelado", "Pendente", "suspenso judicialmente (SCPJ)"],
        "DATA_PAGAMENTO_GRU": pd.to_datetime(["2018-01-10", None, None, None, None]),
        "DATA_DIVIDA_ATIVA": pd.to_datetime([None, None, "2019-05-02", "2019-05-02", None]),
        "STATUS_PARCELAMENTO": [None, "QUITADO", "DEFERIDO - CANCELADO", None, None],
        "VALOR_ORIGINAL_GRU": [100.0, 200.0, 300.0, 400.0, 500.0],
    })
    m = marcar_desfechos(gru)
    assert m["flag_pago"].tolist() == [True, False, False, False, False]
    assert m["flag_parcelamento_deferido"].tolist() == [False, True, False, False, False]
    assert m["flag_divida_ativa"].tolist() == [False, False, True, True, False]
    assert m["flag_pendente"].tolist() == [False, False, False, False, False]
    assert m["valor_pago"].sum() == 100.0 and m["valor_parcelado"].sum() == 200.0
    assert (m["ano"] == 2017).all()
    return "pago, parcelado (quitado), dívida ativa e suspensão separados; valores somam o esperado"


VERIFICACOES_DE_UNIDADE = [
    ("bootstrap_detecta_efeito_conhecido", v_bootstrap_detecta_efeito_conhecido),
    ("bootstrap_nao_inventa_efeito", v_bootstrap_nao_inventa_efeito),
    ("bootstrap_reamostra_operadora_inteira", v_bootstrap_reamostra_operadora_inteira),
    ("razao_observado_ruido_formula", v_razao_observado_ruido_tem_a_formula_declarada),
    ("base_zero_vira_razao_infinita", v_base_zero_vira_razao_infinita),
    ("conversoes_de_tipo", v_conversoes_de_tipo),
    ("estados_da_gru", v_estados_da_gru),
]
