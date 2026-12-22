"""Registra a versão de uma coleta já feita, sem baixar nada.

Lê dados/corrigida/internacoes_coleta.json e grava dados/corrigida/coleta_versao.json com:
identificador da versão, data da coleta, última competência lida, cobertura da janela posterior
de cada ano, arquivos ausentes e o SHA-256 dos arquivos de dados do repositório.

O SHA-256 dos arquivos RD (.dbc) só é calculado pelo extrator, na máquina que tem os arquivos;
quando a coleta não o registrou, fica como null (não se inventa hash).

Rode da raiz do repositório:  python extrator/versao_coleta.py
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comum  # noqa: E402
import extrator  # noqa: E402

PASTA = comum.PASTA_SAIDA


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main():
    with open(os.path.join(PASTA, "internacoes_coleta.json"), encoding="utf-8") as f:
        coleta = json.load(f)
    nomes = sorted(coleta["arquivos"])
    detalhe = {d["arquivo"]: d for d in coleta.get("arquivos_detalhe", [])}
    cobertura = coleta.get("cobertura_da_janela") or extrator.cobertura_da_janela(nomes)
    ultima = max(extrator.competencia_do_arquivo(n) for n in nomes)
    versao = {
        "versao": "coleta-" + coleta["data_da_coleta"][:10],
        "data_da_coleta": coleta["data_da_coleta"],
        "fonte": coleta["fonte"],
        "municipios": coleta["municipios"],
        "periodo": coleta["periodo"],
        "meses_extra_planejados": coleta.get("meses_extra_planejados", extrator.MESES_EXTRA),
        "quantidade_de_arquivos_rd": len(nomes),
        "primeira_competencia": "{}-{:02d}".format(*min(extrator.competencia_do_arquivo(n) for n in nomes)),
        "ultima_competencia": "{}-{:02d}".format(*ultima),
        "arquivos_ausentes": coleta.get("faltando", []),
        "cobertura_da_janela": cobertura,
        "registros_por_etapa": coleta.get("registros_por_etapa"),
        "arquivos_rd": [{"arquivo": n,
                         "competencia": "{}-{:02d}".format(*extrator.competencia_do_arquivo(n)),
                         "bytes": coleta["arquivos"][n],
                         "sha256": detalhe.get(n, {}).get("sha256")} for n in nomes],
        "observacao_sha256_rd": ("SHA-256 dos .dbc registrado pela coleta." if detalhe else
                                 "A coleta de referência foi feita antes de o extrator registrar o "
                                 "SHA-256 dos arquivos .dbc; ficam como null. O tamanho em bytes é o "
                                 "que a coleta registrou."),
        "arquivos_de_dados": {n: sha256(os.path.join(PASTA, n)) for n in sorted(os.listdir(PASTA))
                              if n.endswith(".csv") or n == "internacoes_coleta.json"},
    }
    destino = os.path.join(PASTA, "coleta_versao.json")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(versao, f, ensure_ascii=False, indent=1)
    print(f"{destino}: {versao['versao']}, {len(nomes)} arquivos RD, última competência "
          f"{versao['ultima_competencia']}")


if __name__ == "__main__":
    main()
