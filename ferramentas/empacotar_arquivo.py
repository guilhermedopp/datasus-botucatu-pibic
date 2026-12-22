"""Monta o pacote para depósito em repositório com DOI (não publica nada).

Inclui só arquivos versionados no git, sem materiais/ (terceiros e documento pessoal), e grava um
MANIFEST.sha256 com o hash de cada arquivo. Rode da raiz:
    python ferramentas/empacotar_arquivo.py [--versao coleta-2026-12-22]
Saída em dist/ (fora do git).
"""
import argparse
import hashlib
import json
import os
import subprocess
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUIR = ("materiais/",)


def main():
    with open(os.path.join(RAIZ, "dados", "corrigida", "coleta_versao.json"), encoding="utf-8") as f:
        padrao = json.load(f)["versao"]
    ap = argparse.ArgumentParser()
    ap.add_argument("--versao", default=padrao)
    a = ap.parse_args()
    arquivos = subprocess.run(["git", "-C", RAIZ, "ls-files", "-z"], capture_output=True, text=True,
                              check=True).stdout.split("\0")
    arquivos = [f for f in arquivos if f]
    arquivos = sorted(f for f in arquivos if not f.startswith(EXCLUIR))
    commit = subprocess.run(["git", "-C", RAIZ, "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    os.makedirs(os.path.join(RAIZ, "dist"), exist_ok=True)
    nome = f"datasus-botucatu-pibic-{a.versao}"
    destino = os.path.join(RAIZ, "dist", nome + ".zip")
    manifesto = [f"# commit {commit}"]
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for f in arquivos:
            caminho = os.path.join(RAIZ, f)
            with open(caminho, "rb") as fh:
                manifesto.append(f"{hashlib.sha256(fh.read()).hexdigest()}  {f}")
            z.write(caminho, f"{nome}/{f}")
        z.writestr(f"{nome}/MANIFEST.sha256", "\n".join(manifesto) + "\n")
    print(f"{destino}: {len(arquivos)} arquivos (commit {commit[:7]}; sem {', '.join(EXCLUIR)})")


if __name__ == "__main__":
    main()
