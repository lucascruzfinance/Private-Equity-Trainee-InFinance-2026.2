# -*- coding: utf-8 -*-
"""Scatter por UF: posicionar os estados em relativo x absoluto (Fase 17, P3+).

Dois paineis:
  (1) Deficit habitacional: relativo (%) x absoluto (domicilios) - FJP 2022.
  (2) Inadequacao habitacional (esgoto, componente dominante): relativo (%) x absoluto (domicilios) - Censo 2022.
A tese do autor: so vale quem esta alto NOS DOIS eixos (quadrante superior-direito). Linhas de mediana dividem os
quadrantes; a cor marca a cobertura da Tigre (vermelho = maioria dos domicilios FORA do raio de 600 km = alvo real).
"""
import sys, csv
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import POSSIVEL_MA

SAIDA = POSSIVEL_MA / "mapas"


def carrega():
    # deficit por UF
    def_uf = {}
    for r in csv.DictReader(open(POSSIVEL_MA / "dados" / "deficit_habitacional_uf.csv", encoding="utf-8")):
        def_uf[r["uf_sigla"]] = dict(abs=int(r["deficit_total"]), rel=float(r["deficit_relativo_pct"]))
    # inadequacao (esgoto) agregada por UF a partir do municipio, + cobertura
    ina_abs = defaultdict(float); dom = defaultdict(float); dom_fora = defaultdict(float)
    for r in csv.DictReader(open(POSSIVEL_MA / "dados" / "demanda_habitacao.csv", encoding="utf-8")):
        uf = r["uf"].strip()
        ina_abs[uf] += int(r["esg_inad_n"]); dom[uf] += int(r["domicilios"])
        if r.get("fora_raio_600") == "sim":
            dom_fora[uf] += int(r["domicilios"])
    ina_uf = {uf: dict(abs=ina_abs[uf], rel=100 * ina_abs[uf] / dom[uf],
                       pct_fora=100 * dom_fora[uf] / dom[uf]) for uf in ina_abs}
    return def_uf, ina_uf


def _mediana(xs):
    s = sorted(xs); n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _painel(ax, dados, cobertura, titulo, xlab, ylab):
    import numpy as np
    ufs = sorted(dados)
    xs = [dados[u]["rel"] for u in ufs]
    ys = [dados[u]["abs"] for u in ufs]
    cor = ["#c8102e" if cobertura.get(u, 0) >= 50 else "#2166ac" for u in ufs]
    mx, my = _mediana(xs), _mediana(ys)
    ax.axvline(mx, color="#aaaaaa", ls="--", lw=0.8); ax.axhline(my, color="#aaaaaa", ls="--", lw=0.8)
    # sombrear quadrante alvo (alto-alto)
    ax.axvspan(mx, max(xs) * 1.08, ymin=0, ymax=1, color="#fff4bf", alpha=0.35, zorder=0)
    ax.scatter(xs, ys, c=cor, s=70, edgecolors="white", linewidths=0.8, zorder=3)
    for u, x, y in zip(ufs, xs, ys):
        destaque = x >= mx and y >= my
        ax.annotate(u, (x, y), fontsize=8.5 if destaque else 7, fontweight="bold" if destaque else "normal",
                    xytext=(4, 3), textcoords="offset points",
                    color="#7a0000" if destaque else "#333", zorder=4)
    ax.set_yscale("log")
    ax.set_xlabel(xlab, fontsize=9); ax.set_ylabel(ylab, fontsize=9)
    ax.set_title(titulo, fontsize=10.5, loc="left")
    ax.text(0.99, 0.02, "quadrante-alvo: alto nos dois eixos →", transform=ax.transAxes,
            fontsize=7.5, ha="right", color="#7a6000")


def main():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    def_uf, ina_uf = carrega()
    cobertura = {u: ina_uf[u]["pct_fora"] for u in ina_uf}

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(16.5, 7.8))
    _painel(a1, def_uf, cobertura,
            "Deficit habitacional por UF - FJP 2022",
            "deficit RELATIVO (% dos domicilios da UF)", "deficit ABSOLUTO (domicilios, log)")
    _painel(a2, ina_uf, cobertura,
            "Inadequacao de esgoto por UF - Censo 2022 (componente dominante da inadequacao)",
            "inadequacao RELATIVA (% dos domicilios da UF)", "inadequacao ABSOLUTA (domicilios, log)")

    leg = [Line2D([0], [0], marker="o", color="w", markerfacecolor="#c8102e", markersize=10,
                  label="maioria dos domicilios FORA do raio da Tigre (alvo)"),
           Line2D([0], [0], marker="o", color="w", markerfacecolor="#2166ac", markersize=10,
                  label="maioria DENTRO do raio (ja atendido)")]
    a1.legend(handles=leg, loc="lower right", fontsize=7.8, framealpha=0.9)
    fig.suptitle("Onde a demanda e alta nos DOIS eixos (relativo x absoluto) - foco do greenfield/M&A",
                 fontsize=13, y=0.99, x=0.01, ha="left")
    fig.text(0.01, 0.01,
             "Fonte: FJP, Deficit Habitacional 2022 (por UF); IBGE Censo 2022 (SIDRA 6805, esgoto inadequado por municipio, agregado por UF). "
             "Linhas = mediana das 27 UFs; faixa amarela = quadrante alto-alto. Cor = cobertura pela rede de fabricas da Tigre (raio 600 km).",
             fontsize=7, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    out = SAIDA / "scatter_uf_deficit_inadequacao.png"
    fig.savefig(out, dpi=150, bbox_inches="tight"); print("[PNG]", out)

    # imprimir o quadrante-alvo de cada painel
    for nome, d in (("DEFICIT", def_uf), ("INADEQUACAO", ina_uf)):
        xs = [d[u]["rel"] for u in d]; ys = [d[u]["abs"] for u in d]
        mx, my = _mediana(xs), _mediana(ys)
        alvo = sorted([u for u in d if d[u]["rel"] >= mx and d[u]["abs"] >= my],
                      key=lambda u: -d[u]["abs"])
        print(f"\n{nome} - quadrante alto-alto (rel>={mx:.1f}, abs>={my:,.0f}):")
        for u in alvo:
            flag = "FORA" if cobertura.get(u, 0) >= 50 else "dentro"
            print(f"   {u}: rel {d[u]['rel']:.1f}%  abs {d[u]['abs']:,.0f}  cobertura {cobertura.get(u,0):.0f}% fora -> {flag}")


if __name__ == "__main__":
    main()
