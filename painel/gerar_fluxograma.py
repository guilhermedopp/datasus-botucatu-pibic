"""Gera o fluxograma do pipeline em SVG (docs/assets/fluxograma_pipeline.svg).

O SVG usa currentColor nas linhas e no texto: na página ele segue o tema (claro/escuro);
aberto sozinho ou importado num editor, sai em preto sobre fundo transparente, pronto para
servir de base à figura do artigo. Rode da raiz:  python painel/gerar_fluxograma.py
"""
import os
from xml.sax.saxutils import escape

ETAPAS = [
    ("1", "SIH/DATASUS", ["FTP público do DATASUS", "arquivos RD de São Paulo"]),
    ("2", "Arquivos RD", ["um .dbc por competência", "2015-01 a 2026-10 (142)"]),
    ("3", "Extração corrigida", ["lê até 12 meses depois", "de cada ano; SHA-256"]),
    ("4", "Filtragem", ["residência 350750 e CID", "sem AIH 5 e repetidas"]),
    ("5", "Série diária", ["data de internação", "dias sem registro = 0"]),
    ("6", "Estatística (Python)", ["sazonalidade, Mann-Kendall,", "Theil-Sen, Poisson"]),
    ("7", "dados.json e CSV", ["geração determinística", "versão da coleta"]),
    ("8", "Painel ECharts", ["GitHub Pages", "a página só desenha"]),
]
L, A, G, Y2 = 270, 112, 40, 176  # largura, altura, espaço, y da 2ª linha


def caixa(i, x, y, num, titulo, linhas):
    t = [f'<g class="etapa" transform="translate({x},{y})">',
         f'<rect width="{L}" height="{A}" rx="12" fill="none" stroke="currentColor" stroke-opacity=".45" stroke-width="1.5"/>',
         f'<circle cx="26" cy="28" r="13" fill="currentColor" fill-opacity=".1" stroke="currentColor" stroke-opacity=".5"/>',
         f'<text x="26" y="33" text-anchor="middle" font-size="14" font-weight="600" fill="currentColor">{num}</text>',
         f'<text x="48" y="34" font-size="17" font-weight="600" fill="currentColor">{escape(titulo)}</text>']
    for k, ln in enumerate(linhas):
        t.append(f'<text x="20" y="{66 + k * 22}" font-size="14" fill="currentColor" fill-opacity=".75">{escape(ln)}</text>')
    t.append("</g>")
    return "\n".join(t)


def main():
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    w, h = 4 * L + 3 * G, Y2 + A + 4
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
              f'aria-labelledby="fx-t fx-d" font-family="Inter, Helvetica, Arial, sans-serif">',
              '<title id="fx-t">Fluxo do pipeline de dados</title>',
              '<desc id="fx-d">SIH/DATASUS, arquivos RD, extração corrigida, filtragem por município '
              'e diagnóstico, série diária, processamento estatístico em Python, dados.json e CSV, '
              'painel ECharts.</desc>',
              '<defs><marker id="fx-seta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
              'markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="currentColor"/></marker></defs>']
    for i, (num, tit, lin) in enumerate(ETAPAS):
        x = (i % 4) * (L + G)
        y = 2 if i < 4 else Y2
        partes.append(caixa(i, x, y, num, tit, lin))
        if i % 4 != 3:
            ya = y + A / 2
            partes.append(f'<line x1="{x + L + 4}" y1="{ya}" x2="{x + L + G - 6}" y2="{ya}" stroke="currentColor" '
                          f'stroke-width="1.6" marker-end="url(#fx-seta)"/>')
    # da etapa 4 (fim da 1ª linha) para a 5 (início da 2ª)
    x4 = 3 * (L + G) + L / 2
    partes.append(f'<path d="M{x4} {2 + A + 4} V{(2 + A + Y2) / 2} H{L / 2} V{Y2 - 6}" fill="none" '
                  f'stroke="currentColor" stroke-width="1.6" marker-end="url(#fx-seta)"/>')
    partes.append("</svg>")
    destino = os.path.join(raiz, "docs", "assets", "fluxograma_pipeline.svg")
    with open(destino, "w", encoding="utf-8") as f:
        f.write("\n".join(partes) + "\n")
    print(destino)


if __name__ == "__main__":
    main()
