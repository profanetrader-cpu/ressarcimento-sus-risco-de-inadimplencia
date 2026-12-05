"""Executa as verificações do projeto e falha alto no primeiro problema.

Sem dependência de arcabouço de teste: são asserções diretas, para que a verificação
rode no mesmo contêiner do pipeline e não acrescente uma dependência só para si.
"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

from src.comum.config import RAIZ, parametros, fontes, relativo
from verificacao.dados.contratos import VERIFICACOES_DE_DADOS, Ressalva
from verificacao.unidade.estatistica import VERIFICACOES_DE_UNIDADE


def v_configuracao_completa():
    p = parametros()
    assert p["projeto"]["semente"], "semente ausente: sem ela não há determinismo"
    ini, fim = p["janelas"]["painel_maduro"]
    assert ini < fim, "janela do painel maduro invertida"
    assert p["metrica"]["faixas"] >= 2, "faixas insuficientes para haver gradiente"
    assert p["criterios_de_fracasso"]["limite_inferior_minimo"] < \
        p["criterios_de_fracasso"]["gradiente_minimo"], \
        "o limite inferior precisa ser menor que o gradiente mínimo"
    return f"{len(p)} seções coerentes"


def v_fontes_declaradas():
    f = fontes()["fontes"]
    esperadas = {"ressarcimento", "diops", "iep", "cadastro"}
    assert esperadas <= set(f), f"fontes faltando: {esperadas - set(f)}"
    for nome, meta in f.items():
        assert meta.get("grao"), f"fonte '{nome}' sem grão declarado"
    return f"{len(f)} fontes declaradas, todas com grão"


def v_estrutura_de_camadas():
    """As quatro camadas existem desde o clone limpo (cada uma versiona um `.gitkeep`);
    os dois painéis só passam a existir quando a I2 roda — antes disso a checagem diz
    que não se aplica, em vez de falhar num repositório recém-clonado."""
    for camada in ("1-conformado", "2-integrado", "3-analitico", "4-publicacao"):
        assert (RAIZ / "dados" / "processados" / camada).is_dir(), f"camada ausente: {camada}"
    paineis = [(RAIZ / "dados" / "processados" / "3-analitico" / p).is_dir()
               for p in ("painel-maduro", "painel-fluxo")]
    if not any(paineis):
        return "quatro camadas no lugar; painéis ainda não gerados (I2 não rodou)"
    assert all(paineis), "só um dos dois painéis existe — a I2 parou no meio"
    return "quatro camadas e dois painéis no lugar"


def v_dado_bruto_nao_versionado():
    ignorados = (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
    for padrao in ("dados/brutos/*", "dados/processados/1-conformado/*",
                   "dados/processados/2-integrado/*", "dados/processados/3-analitico/*"):
        assert padrao in ignorados, f"{padrao} precisa ficar fora do versionamento"
    assert not any(l.strip() in ("relatorios/ambiente/*", "relatorios/tabelas/*",
                                 "relatorios/figuras/*") for l in ignorados), \
        "relatórios de ambiente, tabelas e figuras são evidência e devem ser versionados"
    return "bruto e camadas grandes fora do versionamento; resultado publicado dentro"


def v_caminho_relativo_nao_vaza():
    fora = relativo("/etc/hostname")
    assert "/" not in fora, f"caminho de fora da raiz vazou inteiro: {fora}"
    dentro = relativo(RAIZ / "config" / "parametros.yml")
    assert dentro == "config/parametros.yml", dentro
    return "caminhos saem relativos à raiz"


def _exige_falha(descricao: str, excecao, funcao) -> None:
    try:
        funcao()
    except excecao:
        return
    raise AssertionError(f"dado inválido passou sem erro: {descricao}")


def v_dado_invalido_falha_alto():
    """A verificação precisa reprovar dado inválido — verificação que nunca falha não
    verifica nada. Quatro dados inválidos são fabricados de propósito, e cada um tem de
    derrubar a função do pipeline que deveria recusá-lo."""
    import tempfile

    import numpy as np
    import pandas as pd

    from src.comum.bootstrap import bootstrap_gradiente
    from src.comum.fatiar import fatiar, remontar
    from src.comum.registro import resumo_arquivo
    from src.comum.csvseguro import exigir_colunas

    assert resumo_arquivo(RAIZ / "arquivo-que-nao-existe") is None, \
        "resumo de arquivo inexistente deveria ser nulo, não exceção silenciosa"

    with tempfile.TemporaryDirectory() as pasta:
        pasta = Path(pasta)
        original = pasta / "bruto.bin"
        original.write_bytes(bytes(range(256)) * 40)
        info = fatiar(original, pasta / "fatiado", tamanho_maximo=4000)
        assert info["fatiado"] and info["pedacos"] == 3, "fatiamento de teste não fatiou"
        assert remontar(pasta / "fatiado", "bruto.bin", pasta / "volta.bin") == info["sha256"], \
            "remontagem íntegra não devolveu o hash original"
        pedaco = pasta / "fatiado" / "bruto.bin.part001"
        pedaco.write_bytes(pedaco.read_bytes()[:-1] + b"\x00")     # mesmo tamanho, outro conteúdo
        _exige_falha("pedaço do instantâneo corrompido sem mudar de tamanho", RuntimeError,
                     lambda: remontar(pasta / "fatiado", "bruto.bin", pasta / "volta.bin"))

    _exige_falha("arquivo-fonte com coluna a menos que o contrato", ValueError,
                 lambda: exigir_colunas(pd.DataFrame({"A": [1]}), ["A", "B"], "teste"))
    _exige_falha("arquivo-fonte com coluna a mais que o contrato", ValueError,
                 lambda: exigir_colunas(pd.DataFrame({"A": [1], "C": [2]}), ["A"], "teste"))
    _exige_falha("métrica e alvo com tamanhos diferentes", AssertionError,
                 lambda: bootstrap_gradiente(np.arange(10), np.arange(9.0), np.zeros(10),
                                             faixas=2, replicas=10, semente=1))
    return "4 dados inválidos fabricados, 4 recusados com erro"


VERIFICACOES = [
    ("configuracao_completa", v_configuracao_completa),
    ("fontes_declaradas", v_fontes_declaradas),
    ("estrutura_de_camadas", v_estrutura_de_camadas),
    ("dado_bruto_nao_versionado", v_dado_bruto_nao_versionado),
    ("caminho_relativo_nao_vaza", v_caminho_relativo_nao_vaza),
    ("dado_invalido_falha_alto", v_dado_invalido_falha_alto),
] + VERIFICACOES_DE_DADOS + VERIFICACOES_DE_UNIDADE


def main() -> int:
    falhas, ressalvas = 0, 0
    for nome, funcao in VERIFICACOES:
        try:
            print(f"  ✓ {nome:34} {funcao()}")
        except Ressalva as ressalva:
            ressalvas += 1
            print(f"  ⚠ {nome:34} RESSALVA DECLARADA — {ressalva}")
        except Exception:
            falhas += 1
            print(f"  ✗ {nome:34} FALHOU")
            traceback.print_exc(limit=2)
    total = len(VERIFICACOES)
    print(f"\n[verificacao] {total - falhas - ressalvas}/{total} passaram, "
          f"{ressalvas} com ressalva declarada, {falhas} falharam")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
