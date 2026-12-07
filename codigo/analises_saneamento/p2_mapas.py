"""P2 (Fase 29) - mapas e matriz.
1. p2_mapa_operadores_agua_esgoto.png: grupo que presta agua e esgoto em cada municipio (SINISA 2024, dado real).
2. p2_mapa_investimento_per_capita_2024.png: investimento do prestador em agua + esgoto por habitante em 2024 (SINISA, dado real).
3. p2_matriz_demanda_dinheiro.png: quadrantes por UF [est] (apoio analitico; nao vai ao deck sem OK do autor).
4. p2_mapa_matriz_uf.png: UF colorida pelo quadrante [est].
Uso: python -I p2_mapas.py"""
import csv, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mapas"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, coropleta_municipios, desenha_uf_contorno, carrega_uf_geojson  # noqa: E402
from p2_matriz_demanda_dinheiro import grupo  # noqa: E402
from p1_mapas_sse import plantas  # noqa: E402

B = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
OUT = B / "mapas"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
CORES = {
    "Sabesp": "#1f77b4", "Copasa": "#17becf", "Sanepar": "#2ca02c", "Casan": "#98df8a", "Cesan": "#9edae5",
    "Aegea": "#d62728", "Aegea+Cedae": "#ff9896", "capital do RJ (Águas do Rio 1 e 4, Iguá, Rio+)": "#8c0000",
    "Iguá": "#9467bd", "Águas do Brasil": "#e377c2", "BRK": "#ff7f0e", "Cedae": "#c5b0d5",
    "outras privadas": "#8c564b", "municipal (autarquia, prefeitura ou empresa pública)": "#bcbd22",
    "outra economia mista (municipal)": "#dbdb8d", "sem prestador": "#ffffff", "outros": "#7f7f7f",
}
FONTE = ("Fonte: SINISA 2025 (ano de referência 2024), base municipal, Ministério das Cidades; grupos econômicos conforme P2 §2 "
         "(só os confirmados; o resto em 'outras privadas'). Acesso 14/10/2026.")


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def base():
    return list(csv.DictReader(open(B / "dados" / "p2_municipios_prestadores.csv", encoding="utf-8")))


def eixos(ax):
    ax.set_xlim(-58.5, -38.5)
    ax.set_ylim(-34, -14)
    ax.set_aspect(1.0)
    ax.set_xticks([])
    ax.set_yticks([])


def mapa_operadores(mun, plt):
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Patch
    from _comum import carrega_mun_geojson
    geo = {f["properties"]["cod_mun"]: f["geometry"] for f in carrega_mun_geojson()["features"]}
    fig, axs = plt.subplots(1, 2, figsize=(15, 8.5))
    usados = set()
    for ax, serv, tit in ((axs[0], "agua", "Água"), (axs[1], "esg", "Esgoto")):
        polys, cores = [], []
        for x in mun:
            g = grupo(x[serv + "_prestador"], x[serv + "_natureza"])
            usados.add(g)
            geom = geo.get(x["cod_ibge"])
            if not geom:
                continue
            partes = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            for p in partes:
                polys.append(p[0])
                cores.append(CORES.get(g, "#7f7f7f"))
        ax.add_collection(PolyCollection(polys, facecolors=cores, edgecolors="#ffffff", linewidths=0.05))
        desenha_uf_contorno(ax, cor="#333333", lw=0.6)
        for gname, cid, la, lo in plantas():
            if gname == "Tigre":
                ax.scatter(lo, la, c="#000000", s=60, marker="s", edgecolors="white", zorder=6)
                ax.annotate("Tigre " + cid, (lo, la), xytext=(4, 3), textcoords="offset points", fontsize=7, zorder=7)
        eixos(ax)
        ax.set_title(tit, fontsize=11, loc="left")
    leg = [Patch(facecolor=CORES.get(g, "#7f7f7f"), edgecolor="#999999", label=g) for g in CORES if g in usados]
    fig.legend(handles=leg, loc="lower center", ncol=4, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, 0.035))
    fig.suptitle("Quem presta água e esgoto em cada município do Sul e do Sudeste [grupo do prestador, 2024]", fontsize=13, x=0.02, ha="left", y=0.98)
    fig.text(0.02, 0.935, "A água tem dono em quase todo lugar; no esgoto, 358 municípios do RS, 63 de SC e 131 de MG não têm prestador "
             "— é onde a rede ainda não existe", fontsize=9, color="#333")
    fig.text(0.02, 0.0, FONTE, fontsize=6.5, color="#555")
    fig.subplots_adjust(bottom=0.2, top=0.9, wspace=0.02)
    fig.savefig(OUT / "p2_mapa_operadores_agua_esgoto.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def mapa_invest(mun, plt):
    import matplotlib.cm as cm
    import matplotlib.colors as mcolors
    val = {}
    for x in mun:
        pop = fnum(x["pop_total"])
        inv = (fnum(x["inv_agua_prestador"]) or 0) + (fnum(x["inv_esg_prestador"]) or 0)
        if pop:
            val[x["cod_ibge"]] = min(inv / pop, 600)
    fig, ax = plt.subplots(figsize=(9, 9))
    norm = mcolors.Normalize(vmin=0, vmax=600)
    coropleta_municipios(ax, val, "PuBu", norm)
    desenha_uf_contorno(ax)
    eixos(ax)
    fig.suptitle("Investimento do prestador em água e esgoto por habitante em 2024 [R$ por habitante, por município]", fontsize=11.5, x=0.02, ha="left", y=0.93)
    ax.set_title("Só 27% da população vive em municípios que receberam R$ 225 por habitante; 1.931 dos 2.784 municípios ficaram "
                 "abaixo de R$ 100", fontsize=8.5, loc="left", color="#333", pad=6)
    cb = fig.colorbar(cm.ScalarMappable(norm=norm, cmap="PuBu"), ax=ax, shrink=0.45, pad=0.01)
    cb.set_label("R$ por habitante (corte em 600)", fontsize=8)
    fig.text(0.01, 0.02, "Fonte: SINISA 2025 (ref. 2024), base municipal, GFI2024 + GFI2124 (investimento total do prestador) ÷ população "
             "(DFE0001). Valores nominais de 2024. Necessidade estimada pelo Trata Brasil/GO: R$ 225 por habitante ao ano até 2033 (Agência SP).",
             fontsize=6.5, color="#555")
    fig.savefig(OUT / "p2_mapa_investimento_per_capita_2024.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def matriz(plt):
    m = list(csv.DictReader(open(B / "dados" / "p2_matriz_uf.csv", encoding="utf-8")))
    cor_q = {"dinheiro acima": "#1f77b4", "demanda com dinheiro": "#2ca02c", "curto": "#bcbd22", "insuficiente": "#ff7f0e", "sem dinheiro": "#d62728"}

    def cq(q):
        for k, v in cor_q.items():
            if k in q and not (k == "demanda com dinheiro" and ("curto" in q or "insuficiente" in q)):
                return v
        return "#7f7f7f"
    fig, ax = plt.subplots(figsize=(10, 6.5))
    for x in m:
        gx = float(x["gap_pct_pop"])
        lo, mid, hi = float(x["indice_cobertura_min"]), float(x["indice_cobertura_funding"]), float(x["indice_cobertura_max"])
        s = 40 + float(x["km_rede_esgoto_nova"]) / 40
        ax.plot([gx, gx], [lo, hi], color="#999999", lw=1, zorder=1)
        ax.scatter(gx, mid, s=s, color=cq(x["quadrante"]), edgecolors="black", linewidths=0.6, zorder=3, alpha=0.85)
        ax.annotate(x["uf"], (gx, mid), xytext=(7, 5), textcoords="offset points", fontsize=11, weight="bold")
    ax.axhline(1.0, color="#333333", lw=0.8, ls="--")
    ax.axhline(0.6, color="#999999", lw=0.6, ls=":")
    ax.set_yscale("log")
    ax.set_yticks([0.15, 0.3, 0.6, 1, 2, 4, 8])
    ax.set_yticklabels(["0,15", "0,3", "0,6", "1", "2", "4", "8"])
    ax.set_xlabel("Gap até 2033: pessoas a ganhar coleta e tratamento + água, em % da população de 2024")
    ax.set_ylabel("Dinheiro planejado 2026–2033 ÷ necessidade de referência (escala log)")
    ax.set_title("[est] Matriz demanda × dinheiro por UF — apoio analítico, não é dado publicado", fontsize=12, loc="left")
    ax.text(0.01, 0.97, "Bolha = km de rede de esgoto nova até 2033; barra = faixa (base de nível × custo por pessoa).\n"
            "Acima de 1: o dinheiro planejado cobre a necessidade; abaixo de 0,6: falta dinheiro.", transform=ax.transAxes,
            fontsize=8, va="top", color="#333")
    fig.text(0.01, -0.02, "Conta: codigo/analises_saneamento/p2_matriz_demanda_dinheiro.py; P2 §6. Dinheiro planejado = planos e ritmos das "
             "operadoras (tabela PLANOS, cada linha com fonte); necessidade = P1 §3.3 × R$ 5,0–7,8 mil por pessoa [premissa].", fontsize=6.5, color="#555")
    fig.savefig(OUT / "p2_matriz_demanda_dinheiro.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    # mapa por UF
    from matplotlib.patches import Patch
    geo = carrega_uf_geojson()
    qd = {x["uf"]: x["quadrante"] for x in m}
    fig, ax = plt.subplots(figsize=(8, 8))
    for f in geo["features"]:
        sig = f["properties"]["sigla"]
        g = f["geometry"]
        partes = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in partes:
            xs, ys = [q[0] for q in p[0]], [q[1] for q in p[0]]
            ax.fill(xs, ys, color=cq(qd[sig]) if sig in qd else "#f2f2f2", edgecolor="#555555", lw=0.6)
    for x in m:
        pass
    centro = {"SP": (-48.5, -22.3), "RJ": (-42.7, -22.3), "MG": (-44.6, -18.5), "ES": (-40.6, -19.6), "PR": (-51.5, -24.6),
              "SC": (-50.5, -27.3), "RS": (-53.3, -29.7)}
    for x in m:
        cx, cy = centro[x["uf"]]
        ax.text(cx, cy, f"{x['uf']}\n{float(x['indice_cobertura_funding']):.2f}".replace(".", ","), ha="center", va="center", fontsize=9, weight="bold")
    eixos(ax)
    leg = [Patch(facecolor=v, label=k) for k, v in cor_q.items()]
    ax.legend(handles=leg, loc="lower right", fontsize=7.5, frameon=False, title="quadrante [est]", title_fontsize=8)
    fig.suptitle("[est] Dinheiro planejado 2026–2033 ÷ necessidade, por UF", fontsize=12, x=0.02, ha="left", y=0.96)
    fig.text(0.01, 0.02, "Apoio analítico (P2 §6). Não é série publicada; não vai ao deck sem o OK do autor.", fontsize=7, color="#555")
    fig.savefig(OUT / "p2_mapa_matriz_uf.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    OUT.mkdir(parents=True, exist_ok=True)
    mun = base()
    mapa_operadores(mun, plt)
    mapa_invest(mun, plt)
    matriz(plt)
    print("ok", sorted(p.name for p in OUT.glob("p2_*.png")))


if __name__ == "__main__":
    main()
