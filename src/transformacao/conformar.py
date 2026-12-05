"""Conformação — I1/G2: tipos, encoding e chaves; deduplicação pela chave da cobrança.

Lê o instantâneo congelado em `dados/brutos/` (imutável a partir daqui) e escreve tabelas
tipadas em `dados/processados/1-conformado/`. Nenhuma regra de negócio entra aqui — só
tipo, chave e deduplicação; a métrica é construída na I3.

**Motor (ADR-002): um arquivo de origem por vez, memória limitada.** As duas tabelas
grandes — atendimentos (10,5 milhões de linhas) e DIOPS (30 milhões) — nunca existem
inteiras em memória: cada arquivo é lido, tipado e gravado como um grupo de linhas do
Parquet (`pyarrow.parquet.ParquetWriter`) antes de o seguinte ser aberto. O esquema do
Parquet é **declarado aqui, não inferido**: com gravação incremental, um arquivo em que
uma coluna vem inteira vazia mudaria o tipo dessa coluna se o tipo fosse deduzido do
conteúdo.

Tudo é lido primeiro como texto (`dtype=str`) e só então convertido campo a campo com
`comum.tipos` — deixar o `pandas` inferir tipo na leitura apaga o zero à esquerda do
registro de operadora. Toda conversão **conta o que virou nulo**: valor que era texto e
não pôde ser convertido aparece no log e na saída, nunca some em silêncio.
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from collections import Counter

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src.comum.config import CONFORMADO, DADOS_BRUTOS
from src.comum.csvseguro import CADEIA_DE_ENCODING, detectar_encoding, exigir_colunas
from src.comum.registro import Execucao
from src.comum.tipos import (coagidos_para_nulo, competencia_normalizada, data_flex_para_iso,
                              decimal_virgula_para_float, percentual_para_float,
                              registro_ans_normalizado)

# --- ressarcimento ---------------------------------------------------------------------
TEXTO_RESSARCIMENTO = ["COMPETENCIA", "ABI", "NUM_ATENDIMENTO", "TIPO_ATENDIMENTO",
                       "REGISTRO_OPERADORA", "RAZAO_SOCIAL", "MODALIDADE_OPERADORA",
                       "SITUACAO_OPERADORA", "CD_CNES", "STATUS_ANALISE_ATENDIMENTO",
                       "GRU_EMITIDA", "NUMERO_GRU", "SITUACAO_GRU", "STATUS_PARCELAMENTO"]
COLUNAS_VALOR_RESSARCIMENTO = ["VALOR_ATENDIMENTO", "VALOR_COBRADO", "VALOR_ORIGINAL_GRU",
                                "VALOR_ATUALIZADO_GRU"]
COLUNAS_DATA_RESSARCIMENTO = ["DATA_EMISSAO_GRU", "DATA_VENCIMENTO_GRU", "DATA_PAGAMENTO_GRU",
                               "DATA_DIVIDA_ATIVA", "DATA_ATUALIZACAO_ARQUIVO"]
ORDEM_ATENDIMENTOS = ["COMPETENCIA", "ABI", "NUM_ATENDIMENTO", "TIPO_ATENDIMENTO",
                      "REGISTRO_OPERADORA", "RAZAO_SOCIAL", "MODALIDADE_OPERADORA",
                      "SITUACAO_OPERADORA", "CD_CNES", "STATUS_ANALISE_ATENDIMENTO",
                      "VALOR_ATENDIMENTO", "VALOR_COBRADO", "GRU_EMITIDA", "NUMERO_GRU",
                      "SITUACAO_GRU", "VALOR_ORIGINAL_GRU", "VALOR_ATUALIZADO_GRU",
                      "DATA_EMISSAO_GRU", "DATA_VENCIMENTO_GRU", "DATA_PAGAMENTO_GRU",
                      "DATA_DIVIDA_ATIVA", "STATUS_PARCELAMENTO", "DATA_ATUALIZACAO_ARQUIVO",
                      "_arquivo_origem", "ano_competencia"]
COLUNAS_GRU = ["NUMERO_GRU", "REGISTRO_OPERADORA", "COMPETENCIA", "SITUACAO_GRU",
               "VALOR_ORIGINAL_GRU", "VALOR_ATUALIZADO_GRU", "DATA_EMISSAO_GRU",
               "DATA_VENCIMENTO_GRU", "DATA_PAGAMENTO_GRU", "DATA_DIVIDA_ATIVA",
               "STATUS_PARCELAMENTO", "GRU_EMITIDA"]
# Atributos que pertencem à guia, não ao atendimento: precisam ser iguais em toda linha
# da mesma GRU, ou "a primeira linha" deixa de representar a guia.
ATRIBUTOS_DA_GRU = ["REGISTRO_OPERADORA", "SITUACAO_GRU", "VALOR_ORIGINAL_GRU",
                    "DATA_PAGAMENTO_GRU", "DATA_DIVIDA_ATIVA", "STATUS_PARCELAMENTO"]

# --- DIOPS -----------------------------------------------------------------------------
ORDEM_DIOPS = ["DATA", "REG_ANS", "CD_CONTA_CONTABIL", "DESCRICAO", "VL_SALDO_FINAL",
               "ano", "trimestre", "VL_SALDO_INICIAL"]
ESQUEMA_DIOPS = pa.schema([
    ("DATA", pa.timestamp("ns")), ("REG_ANS", pa.string()), ("CD_CONTA_CONTABIL", pa.string()),
    ("DESCRICAO", pa.string()), ("VL_SALDO_FINAL", pa.float64()), ("ano", pa.int64()),
    ("trimestre", pa.int64()), ("VL_SALDO_INICIAL", pa.float64()),
])

# --- IEP e cadastro --------------------------------------------------------------------
VALORES_IEP = ["VALOR_PAGO_ACUMULADO", "VALOR_PARCELADO_ACUMULADO", "VALOR_COBRADO_ACUMULADO"]
VALORES_IEP_5ANOS = [c + "_5ANOS" for c in VALORES_IEP]
# Minimização: o cadastro público traz endereço, telefone, e-mail e nome do representante
# legal de cada operadora. Nada disso entra em análise; fica só no arquivo bruto, como a
# ANS o publica, e não é propagado para as camadas processadas.
COLUNAS_CADASTRO = ["REGISTRO_OPERADORA", "CNPJ", "RAZAO_SOCIAL", "NOME_FANTASIA", "MODALIDADE",
                    "CIDADE", "UF", "REGIAO_DE_COMERCIALIZACAO", "DATA_REGISTRO_ANS",
                    "DATA_DESCREDENCIAMENTO", "MOTIVO_DO_DESCREDENCIAMENTO"]
DATAS_CADASTRO = ["DATA_REGISTRO_ANS", "DATA_DESCREDENCIAMENTO"]


def _esquema_atendimentos() -> pa.Schema:
    tipos = {c: pa.string() for c in TEXTO_RESSARCIMENTO + ["_arquivo_origem", "ano_competencia"]}
    tipos.update({c: pa.float64() for c in COLUNAS_VALOR_RESSARCIMENTO})
    tipos.update({c: pa.timestamp("ns") for c in COLUNAS_DATA_RESSARCIMENTO})
    return pa.schema([(c, tipos[c]) for c in ORDEM_ATENDIMENTOS])


def decodificar(bruto: bytes) -> str:
    """Encoding decidido sobre o arquivo inteiro, não sobre uma amostra do começo — a
    quebra pode estar a megabytes do início."""
    for encoding in CADEIA_DE_ENCODING:
        try:
            bruto.decode(encoding)
            return encoding
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("nenhum-encoding-da-cadeia", bruto, 0, 1, "cadeia esgotada")


def _ler_membro_zip(zf: zipfile.ZipFile, nome: str) -> tuple[pd.DataFrame, str]:
    bruto = zf.read(nome)
    encoding = decodificar(bruto)
    quadro = pd.read_csv(io.BytesIO(bruto), sep=";", encoding=encoding, dtype=str,
                         keep_default_na=False, na_values=["", "ND", "NA", "null"])
    return quadro, encoding


def _sem_linhas_vazias(quadro: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Linha em que **todos** os campos vieram vazios não carrega informação: sai da
    tabela e entra na contagem publicada. Mantê-la infla o número de linhas e cria uma
    chave nula que parece operadora."""
    vazias = quadro.isna().all(axis=1)
    n = int(vazias.sum())
    return (quadro[~vazias].copy(), n) if n else (quadro, 0)


def _converter(quadro: pd.DataFrame, colunas: list[str], conversor, coagidos: Counter) -> None:
    for c in colunas:
        convertido = conversor(quadro[c])
        n = coagidos_para_nulo(quadro[c], convertido)
        if n:
            coagidos[c] += n
        quadro[c] = convertido


def conformar_ressarcimento(execucao: Execucao) -> dict:
    zip_path = DADOS_BRUTOS / "ressarcimento" / "ressarc_SUS_operadora_plano.zip"
    execucao.entrada(zip_path)
    destino_dir = CONFORMADO / "ressarcimento"
    destino_dir.mkdir(parents=True, exist_ok=True)
    esquema = _esquema_atendimentos()
    colunas_csv = [c for c in ORDEM_ATENDIMENTOS if c not in ("_arquivo_origem", "ano_competencia")]

    linhas, sem_gru, divergentes, vazias = 0, 0, 0, 0
    coagidos: Counter = Counter()
    encodings: Counter = Counter()
    primeiras_por_arquivo, chaves_por_arquivo = [], []

    with zipfile.ZipFile(zip_path) as zf, \
            pq.ParquetWriter(destino_dir / "atendimentos.parquet", esquema) as escritor:
        membros = sorted(zf.namelist())
        for nome in membros:
            q, encoding = _ler_membro_zip(zf, nome)
            encodings[encoding] += 1
            exigir_colunas(q, colunas_csv, nome)
            q, n_vazias = _sem_linhas_vazias(q)
            vazias += n_vazias
            # Conversão POR MEMBRO (por ano): o formato de data é detectado na própria
            # coluna, e supor que os 25 anos seguem o formato do primeiro leria errado
            # qualquer ano que divergisse.
            _converter(q, COLUNAS_VALOR_RESSARCIMENTO, decimal_virgula_para_float, coagidos)
            _converter(q, COLUNAS_DATA_RESSARCIMENTO, data_flex_para_iso, coagidos)
            q["REGISTRO_OPERADORA"] = registro_ans_normalizado(q["REGISTRO_OPERADORA"])
            q["_arquivo_origem"] = nome
            q["ano_competencia"] = q["COMPETENCIA"].str.slice(0, 4)

            escritor.write_table(pa.Table.from_pandas(q[ORDEM_ATENDIMENTOS], schema=esquema,
                                                       preserve_index=False))
            linhas += len(q)

            com_gru = q[q["NUMERO_GRU"].notna()]
            sem_gru += len(q) - len(com_gru)
            por_gru = com_gru.groupby("NUMERO_GRU", observed=True)
            divergentes += int((por_gru[ATRIBUTOS_DA_GRU].nunique(dropna=False) > 1)
                               .any(axis=1).sum())
            primeiras_por_arquivo.append(
                com_gru.drop_duplicates(subset="NUMERO_GRU", keep="first")[COLUNAS_GRU])
            chaves_por_arquivo.append(
                com_gru[["NUMERO_GRU", "REGISTRO_OPERADORA", "ano_competencia"]].drop_duplicates())
    execucao.saida(destino_dir / "atendimentos.parquet")

    # "Nenhuma cobrança cruza ano ou operadora" — verificado, não suposto (ADR-004).
    chaves = pd.concat(chaves_por_arquivo, ignore_index=True)
    checagem = chaves.groupby("NUMERO_GRU", observed=True).agg(
        operadoras_distintas=("REGISTRO_OPERADORA", "nunique"),
        anos_distintos=("ano_competencia", "nunique"),
    )

    # Uma linha por GRU: a primeira ocorrência, na ordem dos arquivos (ano crescente). As
    # guias que consolidam atendimentos de dois anos ficam atribuídas ao mais antigo.
    gru = (pd.concat(primeiras_por_arquivo, ignore_index=True)
             .drop_duplicates(subset="NUMERO_GRU", keep="first"))
    assert not gru.empty, "nenhuma GRU no instantâneo — lado vazio é erro, não zero"
    gru.to_parquet(destino_dir / "gru.parquet", index=False)
    execucao.saida(destino_dir / "gru.parquet")

    resultado = {
        "linhas_atendimento": int(linhas),
        "membros_lidos": len(membros),
        "grus_distintas": int(gru["NUMERO_GRU"].nunique()),
        "atendimentos_sem_gru_emitida": int(sem_gru),
        "grus_com_mais_de_uma_operadora": int((checagem["operadoras_distintas"] > 1).sum()),
        "grus_com_mais_de_um_ano": int((checagem["anos_distintos"] > 1).sum()),
        "grus_com_atributo_divergente_entre_linhas": divergentes,
        "linhas_totalmente_vazias_descartadas": vazias,
        "valores_coagidos_para_nulo": dict(coagidos),
        "encodings": dict(encodings),
    }
    execucao.evento("ressarcimento conformado", **resultado)
    return resultado


def _safra_diops(colunas: list[str]) -> str:
    return "com_saldo_inicial" if "VL_SALDO_INICIAL" in colunas else "somente_saldo_final"


def conformar_diops(execucao: Execucao) -> dict:
    base = DADOS_BRUTOS / "diops"
    destino_dir = CONFORMADO / "diops"
    destino_dir.mkdir(parents=True, exist_ok=True)
    colunas_base = ["DATA", "REG_ANS", "CD_CONTA_CONTABIL", "DESCRICAO", "VL_SALDO_FINAL"]

    linhas, arquivos = 0, 0
    layouts: Counter = Counter()
    coagidos: Counter = Counter()
    vazias_por_arquivo: dict = {}
    formatos_de_data: Counter = Counter()
    operadoras: set = set()

    with pq.ParquetWriter(destino_dir / "demonstracoes.parquet", ESQUEMA_DIOPS) as escritor:
        for ano_dir in sorted(base.iterdir()):
            if not ano_dir.is_dir():
                continue
            for zip_path in sorted(ano_dir.glob("*.zip")):
                execucao.entrada(zip_path)
                trimestre, ano = int(zip_path.stem[0]), int(ano_dir.name)
                with zipfile.ZipFile(zip_path) as zf:
                    nomes = zf.namelist()
                    assert len(nomes) == 1, f"{zip_path.name}: esperava 1 membro, veio {nomes}"
                    q, _ = _ler_membro_zip(zf, nomes[0])
                safra = _safra_diops(list(q.columns))
                layouts[safra] += 1
                esperadas = colunas_base + (["VL_SALDO_INICIAL"] if safra == "com_saldo_inicial" else [])
                exigir_colunas(q, esperadas, zip_path.name)
                q, n_vazias = _sem_linhas_vazias(q)
                if n_vazias:
                    vazias_por_arquivo[zip_path.name] = n_vazias

                # O formato de data varia de um trimestre para o outro, sem acompanhar o
                # layout de colunas (há DD/MM/AAAA, AAAA-MM-DD e AAAA/MM/DD) — por isso a
                # conversão é POR ARQUIVO. Detectar o formato numa coluna já concatenada
                # leria o de um único arquivo e transformaria todos os outros em nulo.
                amostra_data = q["DATA"].dropna()
                formatos_de_data[re.sub(r"\d", "9", amostra_data.iloc[0]) if len(amostra_data) else "vazio"] += 1
                _converter(q, ["DATA"], data_flex_para_iso, coagidos)
                _converter(q, ["VL_SALDO_FINAL"], decimal_virgula_para_float, coagidos)
                if "VL_SALDO_INICIAL" in q.columns:
                    _converter(q, ["VL_SALDO_INICIAL"], decimal_virgula_para_float, coagidos)
                else:
                    q["VL_SALDO_INICIAL"] = np.nan
                q["REG_ANS"] = registro_ans_normalizado(q["REG_ANS"])
                q["CD_CONTA_CONTABIL"] = q["CD_CONTA_CONTABIL"].str.strip()
                q["ano"], q["trimestre"] = ano, trimestre

                escritor.write_table(pa.Table.from_pandas(q[ORDEM_DIOPS], schema=ESQUEMA_DIOPS,
                                                           preserve_index=False))
                linhas += len(q)
                arquivos += 1
                operadoras.update(q["REG_ANS"].dropna().unique())
    assert arquivos, "nenhum arquivo do DIOPS em dados/brutos/ — lado vazio é erro, não zero"
    execucao.saida(destino_dir / "demonstracoes.parquet")

    resultado = {
        "linhas": int(linhas), "arquivos": arquivos,
        "operadoras_distintas": len(operadoras), "layouts": dict(layouts),
        "formatos_de_data": dict(formatos_de_data),
        "linhas_totalmente_vazias_descartadas": vazias_por_arquivo,
        "valores_coagidos_para_nulo": dict(coagidos),
    }
    execucao.evento("diops conformado", **resultado)
    return resultado


def conformar_iep(execucao: Execucao) -> dict:
    base = DADOS_BRUTOS / "iep"
    quadros = []
    coagidos: Counter = Counter()
    for caminho in sorted(base.glob("*.csv")):
        execucao.entrada(caminho)
        encoding, _ = detectar_encoding(caminho)
        q = pd.read_csv(caminho, sep=";", encoding=encoding, dtype=str,
                         keep_default_na=False, na_values=["", "ND"])
        q.columns = [c.strip('"') for c in q.columns]
        # `.str` preserva o nulo; `astype(str)` o transformaria no texto "nan", que
        # depois contaria como campo preenchido no perfil de qualidade.
        for col in q.columns:
            q[col] = q[col].str.strip('"')
        _converter(q, VALORES_IEP, decimal_virgula_para_float, coagidos)
        _converter(q, ["INDICE_ADIMPLENCIA"], percentual_para_float, coagidos)
        if "DT_ATUALIZACAO" in q.columns:   # safra mensal de 13 colunas
            _converter(q, VALORES_IEP_5ANOS, decimal_virgula_para_float, coagidos)
            _converter(q, ["INDICE_ADIMPLENCIA_5ANOS"], percentual_para_float, coagidos)
            _converter(q, ["DT_ATUALIZACAO"], data_flex_para_iso, coagidos)
        q["_arquivo_origem"] = caminho.name
        quadros.append(q)
    assert quadros, "nenhum arquivo do IEP em dados/brutos/ — lado vazio é erro, não zero"
    completo = pd.concat(quadros, ignore_index=True, sort=False)

    formatos_de_competencia = (completo["COMPETENCIA"].str.replace(r"\d", "9", regex=True)
                               .value_counts().to_dict())
    completo["COMPETENCIA"] = competencia_normalizada(completo["COMPETENCIA"])
    completo["CODIGO_OPERADORA"] = registro_ans_normalizado(completo["CODIGO_OPERADORA"])

    destino_dir = CONFORMADO / "iep"
    destino_dir.mkdir(parents=True, exist_ok=True)
    completo.to_parquet(destino_dir / "indice.parquet", index=False)
    execucao.saida(destino_dir / "indice.parquet")

    # Quebra de monotonicidade: numa série acumulada por operadora, o valor cobrado não
    # pode cair de uma competência para a seguinte. Tratamento definido aqui (ADR-005):
    # a quebra é contada e marcada, não corrigida — corrigi-la em silêncio esconderia
    # republicação de safra, que é informação, não ruído.
    ordenado = completo.sort_values(["CODIGO_OPERADORA", "COMPETENCIA"], kind="stable")
    delta = ordenado.groupby("CODIGO_OPERADORA", observed=True)["VALOR_COBRADO_ACUMULADO"].diff()
    quebras = int((delta < 0).sum())
    operadoras_com_quebra = int(ordenado.loc[delta < 0, "CODIGO_OPERADORA"].nunique())

    resultado = {
        "linhas": int(len(completo)), "arquivos": len(quadros),
        "operadoras_distintas": int(completo["CODIGO_OPERADORA"].nunique()),
        "competencias_distintas": int(completo["COMPETENCIA"].nunique()),
        "formatos_de_competencia_na_origem": formatos_de_competencia,
        "quebras_de_monotonicidade": quebras, "operadoras_com_quebra": operadoras_com_quebra,
        "valores_coagidos_para_nulo": dict(coagidos),
    }
    execucao.evento("iep conformado", **resultado)
    return resultado


def conformar_cadastro(execucao: Execucao) -> dict:
    base = DADOS_BRUTOS / "cadastro"
    destino_dir = CONFORMADO / "cadastro"
    destino_dir.mkdir(parents=True, exist_ok=True)
    resultado = {}
    coagidos: Counter = Counter()
    for nome_csv, rotulo in [("Relatorio_cadop.csv", "ativas"),
                              ("Relatorio_cadop_canceladas.csv", "canceladas")]:
        caminho = base / nome_csv
        execucao.entrada(caminho)
        encoding, _ = detectar_encoding(caminho)
        q = pd.read_csv(caminho, sep=";", encoding=encoding, dtype=str,
                         keep_default_na=False, na_values=[""])
        assert not q.empty, f"{nome_csv} vazio — lado vazio é erro, não zero"
        manter = [c for c in COLUNAS_CADASTRO if c in q.columns]
        assert {"REGISTRO_OPERADORA", "UF", "MODALIDADE"} <= set(manter), \
            f"{nome_csv}: colunas-chave ausentes do cadastro"
        q = q[manter].copy()
        _converter(q, [c for c in DATAS_CADASTRO if c in q.columns], data_flex_para_iso, coagidos)
        q["REGISTRO_OPERADORA"] = registro_ans_normalizado(q["REGISTRO_OPERADORA"])
        q["situacao"] = rotulo
        saida = destino_dir / f"{rotulo}.parquet"
        q.to_parquet(saida, index=False)
        execucao.saida(saida)
        resultado[rotulo] = int(len(q))
    resultado["valores_coagidos_para_nulo"] = dict(coagidos)
    execucao.evento("cadastro conformado", **resultado)
    return resultado


ETAPAS = {"ressarcimento": conformar_ressarcimento, "diops": conformar_diops,
          "iep": conformar_iep, "cadastro": conformar_cadastro}


def main() -> int:
    """Sem argumento conforma as quatro fontes; com nomes de fonte, só essas — útil para
    refazer uma fonte pequena sem reprocessar as duas grandes."""
    pedidas = sys.argv[1:] or list(ETAPAS)
    desconhecidas = [p for p in pedidas if p not in ETAPAS]
    if desconhecidas:
        raise SystemExit(f"fonte desconhecida: {desconhecidas} (use {list(ETAPAS)})")
    with Execucao("i1_conformacao") as execucao:
        coagidos_total = 0
        for rotulo in pedidas:
            resultado = ETAPAS[rotulo](execucao)
            print(f"[conformar] {rotulo}: {resultado}")
            coagidos_total += sum(resultado.get("valores_coagidos_para_nulo", {}).values())
        if coagidos_total:
            print(f"[conformar] AVISO: {coagidos_total} valor(es) não nulo(s) na origem viraram "
                  "nulo na conversão de tipo — detalhe por coluna acima e no log.")
        else:
            print("[conformar] nenhum valor não nulo virou nulo na conversão de tipo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
