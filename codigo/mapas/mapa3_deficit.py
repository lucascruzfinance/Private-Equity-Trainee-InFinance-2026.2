# -*- coding: utf-8 -*-
"""Mapa 3 - Deficit habitacional (driver das incorporadoras), FJP 2022, por UF (Fase 17, P2).

Deficit municipal nao e publico (FJP so divulga ate UF/RM); por isso a coropleta e por UF.
Le possivel_ma/dados/deficit_habitacional_uf.csv (Tabela 1 do relatorio FJP 2022) e desenha o deficit
absoluto por UF + as fabricas da Tigre e o raio de 600 km, para contrastar com a inadequacao (Mapa 2).
"""
import sys, csv
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import POSSIVEL_MA, carrega_uf_geojson, plantas_tigre_br_ativas, circulo_geodesico

CSV = POSSIVEL_MA / "dados" / "deficit_habitacional_uf.csv"
SAIDA = POSSIVEL_MA / "mapas"
RAIO = 600.0
COR_TIGRE = "#c8102e"


def main():
    rows = {r["uf_sigla"]: r for r in csv.DictReader(open(CSV, encoding="utf-8"))}
    _coropleta(rows)
    _resumo(rows)


def _coropleta(rows):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    import matplotlib.cm as cm, matplotlib.colors as mcolors

    gj = carrega_uf_geojson()
    polys, vals, rotulos = [], [], []
    for f in gj["features"]:
        sig = f["properties"]["sigla"]
        r = rows.get(sig)
        if not r:
            continue
        v = int(r["deficit_total"])
        geom = f["geometry"]
        partes = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for p in partes:
            polys.append([(x, y) for x, y in p[0]]); vals.append(v)
        # rotulo no centroide aproximado do maior anel
        maior = max(partes, key=lambda p: len(p[0]))[0]
        cx = sum(q[0] for q in maior) / len(maior); cy = sum(q[1] for q in maior) / len(maior)
        rotulos.append((cx, cy, sig, v, float(r["deficit_relativo_pct"])))

    fig, ax = plt.subplots(figsize=(11, 11))
    norm = mcolors.LogNorm(vmin=25000, vmax=1300000)
    pc = PolyCollection(polys, array=np.array(vals), cmap="PuBuGn", norm=norm,
                        edgecolors="#6b6b6b", linewidths=0.4)
    ax.add_collection(pc)
    for cx, cy, sig, v, rel in rotulos:
        ax.annotate(f"{sig}\n{v/1000:.0f}k ({rel:.0f}%)", (cx, cy), fontsize=6.6, ha="center", va="center",
                    color="#10303a", zorder=6)
    for la, lo in plantas_tigre_br_ativas(incluir_indicio=False):
        c = circulo_geodesico(la, lo, RAIO)
        ax.plot([p[0] for p in c], [p[1] for p in c], color=COR_TIGRE, lw=1.3, zorder=4)
        ax.scatter(lo, la, c=COR_TIGRE, s=60, edgecolors="white", linewidths=0.8, zorder=5, marker="s")
    ax.set_xlim(-74, -33); ax.set_ylim(-34, 6); ax.set_aspect(1.0)
    ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Deficit habitacional por UF - FJP 2022 [domicilios; e % dos domicilios da UF]",
                 fontsize=13, y=0.93, x=0.12, ha="left")
    ax.set_title("O volume absoluto (incorporadora) esta no SE, dentro do raio; o deficit RELATIVO alto esta no "
                 "Norte, fora. Quadrado = fabrica Tigre ativa.", fontsize=9, loc="left", color="#333", pad=6)
    cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap="PuBuGn"), ax=ax, shrink=0.5, pad=0.01)
    cb.set_label("deficit habitacional total (domicilios, escala log)", fontsize=8)
    fig.text(0.01, 0.02,
             "Fonte: Fundacao Joao Pinheiro, Deficit Habitacional no Brasil 2022 (base PnadC 2022/CadUnico 2021), Tabela 1; acesso 09/10/2026. "
             "Deficit por municipio nao e publicado pela FJP [A PRODUZIR]. Rotulo: deficit absoluto (milhares) e relativo (%).",
             fontsize=7, color="#555")
    out = SAIDA / "mapa3_deficit.png"
    fig.savefig(out, dpi=150, bbox_inches="tight"); print("[PNG]", out)


def _resumo(rows):
    # Tigre ativa esta em SC, SP, PE, PR -> UFs "proximas" do raio (grosseiro) x N/NE/CO fora
    dentro_regioes = {"Sudeste", "Sul"}  # majoritariamente dentro/perto do raio
    br = sum(int(r["deficit_total"]) for r in rows.values())
    se_sul = sum(int(r["deficit_total"]) for r in rows.values() if r["regiao"] in dentro_regioes)
    n_ne_co = br - se_sul
    print(f"\nBrasil deficit 2022: {br:,} domicilios")
    print(f"  Sudeste+Sul (grosso modo dentro/perto do raio): {se_sul:,} ({100*se_sul/br:.0f}%)")
    print(f"  Norte+Nordeste+Centro-Oeste (vazio): {n_ne_co:,} ({100*n_ne_co/br:.0f}%)")
    top = sorted(rows.values(), key=lambda r: -int(r["deficit_total"]))[:8]
    print("  Top UF (absoluto):", ", ".join(f"{r['uf_sigla']} {int(r['deficit_total'])//1000}k" for r in top))
    topr = sorted(rows.values(), key=lambda r: -float(r["deficit_relativo_pct"]))[:6]
    print("  Top UF (relativo):", ", ".join(f"{r['uf_sigla']} {r['deficit_relativo_pct']}%" for r in topr))


if __name__ == "__main__":
    main()
