"""P3 (Fase 29) - mapa da demanda de tubo por UF [est], fabricas (dado real) e contas-alvo [est].
Saida: mapas/p3_mapa_demanda_tubo_fabricas_contas.png (apoio analitico; a demanda e a matriz sao [est] e nao vao ao deck como
grafico factual sem o OK do autor). Uso: python -I p3_mapas.py"""
import csv, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mapas"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, carrega_uf_geojson  # noqa: E402
from p1_mapas_sse import plantas  # noqa: E402
from p2_mapas import eixos  # noqa: E402

B = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
CENTRO = {"SP": (-48.5, -22.3), "RJ": (-42.7, -22.3), "MG": (-44.6, -18.5), "ES": (-40.6, -19.6), "PR": (-51.5, -24.6),
          "SC": (-50.5, -27.3), "RS": (-53.3, -29.7)}
COR_G = {"Tigre": "#f28e2b", "Amanco Wavin": "#4e79a7", "Krona": "#59a14f"}


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    kt = defaultdict(float)
    for r in csv.DictReader(open(B / "dados/demanda_tubo_uf_ano.csv", encoding="utf-8")):
        if r["cenario"] == "base" and r["material"] == "PVC" and int(r["ano"]) <= 2033:
            kt[r["uf"]] += float(r["kt"])
    mat = list(csv.DictReader(open(B / "dados/p3_matriz_uf_comprador.csv", encoding="utf-8")))
    alvo = defaultdict(list)
    for x in mat:
        if x["conta_alvo"] == "sim":
            alvo[x["uf"]].append(f"{x['rank_base']}. {x['comprador'].split(' (')[0][:26]} — onda {x['onda'].split(' ')[0]}")
    vmax = max(kt.values())
    cmap = plt.get_cmap("Oranges")
    fig, ax = plt.subplots(figsize=(10, 9))
    for f in carrega_uf_geojson()["features"]:
        sig = f["properties"]["sigla"]
        g = f["geometry"]
        partes = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in partes:
            xs, ys = [q[0] for q in p[0]], [q[1] for q in p[0]]
            cor = cmap(0.15 + 0.8 * kt[sig] / vmax) if sig in kt else "#f2f2f2"
            ax.fill(xs, ys, color=cor, edgecolor="#555555", lw=0.6)
    for uf in UFS:
        cx, cy = CENTRO[uf]
        ax.text(cx, cy, f"{uf}\n{kt[uf]:,.0f} kt".replace(",", "."), ha="center", va="center", fontsize=9.5, weight="bold")
    vistos = set()
    for g, cid, la, lo in plantas():
        if g not in COR_G or cid.strip() == "Blumenau":   # Krona Blumenau = Grupo Linear (ralos), so indicio
            continue
        off = {"Tigre": (0, 0), "Amanco Wavin": (0.25, 0.18), "Krona": (-0.25, 0.18)}[g]
        ax.scatter(lo + off[0], la + off[1], s=70, marker="^" if g == "Tigre" else "o", color=COR_G[g], edgecolor="black", lw=0.6, zorder=5)
        vistos.add(g)
    txt = "\n".join(f"{uf}: " + "; ".join(alvo[uf]) for uf in UFS if alvo[uf])
    ax.text(-58.3, -14.3, "Contas-alvo [est] (rank · comprador · onda)\n" + txt, fontsize=6.6, va="top", ha="left",
            bbox=dict(facecolor="white", edgecolor="#999", alpha=0.9))
    eixos(ax)
    ax.set_xlim(-58.5, -38.5)
    leg = [Line2D([0], [0], marker="^" if g == "Tigre" else "o", color="w", markerfacecolor=c, markeredgecolor="black", markersize=8,
                  label=f"fábrica de tubo — {g}") for g, c in COR_G.items() if g in vistos]
    leg.append(Patch(facecolor=cmap(0.6), label="PVC de saneamento 2026–2033 [est], base"))
    ax.legend(handles=leg, loc="lower right", fontsize=7.5, frameon=False)
    fig.suptitle("[est] Demanda de tubo de PVC de saneamento 2026–2033 por UF, fábricas e contas-alvo", fontsize=12, x=0.02, ha="left", y=0.96)
    fig.text(0.01, 0.02, "Demanda: capex planejado (P2) × intensidade de PVC observada em 2024 (133 kt ÷ R$ 27,9 bi; IBPVC e SINISA), ajustada pela "
             "fatia de rede da UF. Fábricas: fabricas.csv (dado real). Apoio analítico; não vai ao deck sem o OK do autor.", fontsize=6.5, color="#555", wrap=True)
    out = B / "mapas/p3_mapa_demanda_tubo_fabricas_contas.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main()
