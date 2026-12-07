"""P1 (Fase 29) - mapa municipal do gap de esgoto nos sete estados do Sul e Sudeste (Censo 2022, dado real) com as fabricas
de tubos da Tigre e das concorrentes (fabricas.csv, geocodificadas no cache da Fase 17).
Saida: 05_analises_e_teses/teses/saneamento_sul_sudeste/mapas/p1_mapa_gap_esgoto_sse.png"""
import csv, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mapas"))
from _comum import (RAIZ, POSSIVEL_MA, coropleta_municipios, desenha_uf_contorno, _le_cache)  # noqa: E402

B = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
UFS = {"SP", "RJ", "MG", "ES", "PR", "SC", "RS"}


def plantas():
    cache = _le_cache()
    out = []
    for r in csv.DictReader(open(POSSIVEL_MA / "dados" / "fabricas.csv", encoding="utf-8")):
        if r["pais"].strip() != "Brasil" or r["status"].startswith("fechada") or r["uf"].strip() not in UFS:
            continue
        if r["grupo"] == "Tigre" and r["marca"].strip() != "Tubos e Conexoes":
            continue
        ch = f"{r['cidade'].strip()}|{r['uf'].strip()}|Brasil"
        if ch in cache:
            out.append((r["grupo"], r["cidade"], float(cache[ch][0]), float(cache[ch][1])))
        else:
            print("sem coordenada:", ch)
    return out


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.cm as cm
    import matplotlib.colors as mcolors

    val = {}
    for x in csv.DictReader(open(B / "dados" / "p1_municipios_gap.csv", encoding="utf-8")):
        val[x["cod_ibge"]] = 100 - float(x["pct_rede_mais_fossa_ligada"])
    fig, ax = plt.subplots(figsize=(9, 9))
    norm = mcolors.Normalize(vmin=0, vmax=100)
    coropleta_municipios(ax, val, "YlOrBr", norm)
    desenha_uf_contorno(ax)
    cores = {"Tigre": "#c8102e", "Amanco Wavin": "#1f4e9c", "Krona": "#2e7d32"}
    vistos = set()
    for g, cid, la, lo in plantas():
        c = cores.get(g, "#555555")
        ax.scatter(lo, la, c=c, s=80 if g == "Tigre" else 45, marker="s" if g == "Tigre" else "o",
                   edgecolors="white", linewidths=0.8, zorder=6, label=g if g not in vistos else None)
        vistos.add(g)
        ax.annotate(cid, (lo, la), xytext=(4, 3), textcoords="offset points", fontsize=7, color=c, zorder=7)
    ax.set_xlim(-58.5, -38.5)
    ax.set_ylim(-34, -14)
    ax.set_aspect(1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    fig.suptitle("Domicilios sem rede de esgoto por municipio no Sul e Sudeste [% dos domicilios, Censo 2022]",
                 fontsize=12, y=0.97, x=0.12, ha="left")
    ax.set_title("O gap esta no oeste do PR e de SC, no RS, no norte de MG e no ES; SP esta quase coberto. "
                 "As fabricas da Tigre (Rio Claro e Joinville) estao dentro da regiao", fontsize=8.5, loc="left", color="#333", pad=6)
    cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap="YlOrBr"), ax=ax, shrink=0.45, pad=0.01)
    cb.set_label("% de domicilios sem rede geral/pluvial nem fossa ligada a rede", fontsize=8)
    fig.text(0.01, 0.02, "Fonte: IBGE, Censo 2022, Resultados do Universo, tabela SIDRA 6805 (tipo de esgotamento sanitario), via API, "
             "acesso 14/10/2026. Fabricas: 05_analises_e_teses/possivel_ma/dados/fabricas.csv (Fase 17). 'Rede geral ou pluvial' inclui "
             "galeria pluvial: superestima a coleta real.", fontsize=6.5, color="#555")
    out = B / "mapas" / "p1_mapa_gap_esgoto_sse.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print("[PNG]", out)


if __name__ == "__main__":
    main()
