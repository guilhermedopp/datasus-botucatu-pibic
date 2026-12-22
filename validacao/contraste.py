"""Contraste WCAG 2.x das cores do painel (docs/assets/painel.css) sobre os fundos de cada tema.
Rode da raiz:  python validacao/contraste.py
Texto normal precisa de 4,5:1; marcas gráficas e componentes de interface, de 3:1 (WCAG 1.4.11)."""

TEMAS = {
    "claro": {"fundo": "#F8FAFC", "cartao": "#FFFFFF",
              "cores": {"texto": "#0F172A", "texto secundário": "#5B5F6B", "destaque": "#1D4ED8",
                        "respiratórias": "#2563EB", "cardiovasculares": "#C2410C", "diarreicas": "#0F766E",
                        "borda de controle": "#8A90A0"}},
    "escuro": {"fundo": "#0D0E18", "cartao": "#161827",
               "cores": {"texto": "#ECEEF6", "texto secundário": "#A3A7B8", "destaque": "#8F99FF",
                         "respiratórias": "#338CED", "cardiovasculares": "#E76624", "diarreicas": "#00A888",
                         "borda de controle": "#646A82"}},
}


def lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contraste(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


if __name__ == "__main__":
    falhas = 0
    for tema, t in TEMAS.items():
        for nome, cor in t["cores"].items():
            for fundo in ("fundo", "cartao"):
                r = contraste(cor, t[fundo])
                minimo = 3.0 if nome == "borda de controle" else 4.5
                ok = r >= minimo
                falhas += not ok
                print(f"{tema:6} {nome:18} {cor} sobre {fundo:6} {t[fundo]}: {r:5.2f}:1 "
                      f"{'ok' if ok else 'ABAIXO'} (mínimo {minimo}:1)")
    print("\nTodos acima do mínimo." if not falhas else f"\n{falhas} combinação(ões) abaixo do mínimo.")
