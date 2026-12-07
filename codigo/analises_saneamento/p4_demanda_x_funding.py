"""P4 (Fase 29) - grafico X x Y por UF: demanda de saneamento como MIX (acesso a agua + coleta de esgoto + tratamento de esgoto) contra o
funding / perspectiva de investimento 2026-2033. [est]: apoio analitico, nao vai ao deck como grafico factual sem o OK do autor.

Painel A (X x Y): X = necessidade de investimento ate 2033 em R$ bi (ponto medio da faixa do P2 §6.3; barra = faixa baixa-alta);
  Y = dinheiro planejado 2026-2033 em R$ bi (ponto medio do P2 §6.2; barra = faixa); bolha = pessoas a ganhar agua + coleta e tratamento
  (P1); diagonal = dinheiro igual a necessidade (indice 1,0).
Painel B: de que e feita a necessidade de cada UF, a R$ 7,8 mil por pessoa incorporada (custo historico das 7 UF, P1): agua = pessoas a ganhar
  agua x 7,8 mil; coleta = pessoas a ganhar coleta x 7,8 mil; tratamento = pessoas ja coletadas sem tratamento x 7,8 mil / 3 [premissa do P2].
Saidas: mapas/p4_demanda_x_funding_uf.png e dados/p4_demanda_x_funding_uf.csv. Uso: python -I p4_demanda_x_funding.py"""
import csv, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

B = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
RS_PESSOA = 7810.05  # P1: custo historico por pessoa incorporada das 7 UF (2013-2022, R$ de 2024)
COR = {"SP": "#1f77b4", "RJ": "#d62728", "MG": "#17becf", "ES": "#9467bd", "PR": "#2ca02c", "SC": "#ff7f0e", "RS": "#8c564b"}


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["text.usetex"] = False
    plt.rcParams["text.parse_math"] = False
    mat = {x["uf"]: x for x in csv.DictReader(open(B / "dados/p2_matriz_uf.csv", encoding="utf-8"))}
    gap = {x["uf"]: x for x in csv.DictReader(open(B / "dados/p1_gap_fisico.csv", encoding="utf-8"))}
    linhas = []
    for u in UFS:
        m, g = mat[u], gap[u]
        nl, nh = float(m["necessidade_ref_rs_bi_baixa"]), float(m["necessidade_ref_rs_bi_alta"])
        dl, dh = float(m["dinheiro_planejado_rs_bi_baixo"]), float(m["dinheiro_planejado_rs_bi_alto"])
        ag = float(g["pessoas_a_ganhar_agua_ate_2033"]) * RS_PESSOA / 1e9
        co = float(g["pessoas_a_ganhar_coleta_ate_2033"]) * RS_PESSOA / 1e9
        tr = float(g["  das_quais_ja_coletadas_sem_tratamento"]) * RS_PESSOA / 3 / 1e9
        linhas.append({"uf": u, "necessidade_baixa": nl, "necessidade_alta": nh, "necessidade_media": (nl + nh) / 2, "dinheiro_baixo": dl,
                       "dinheiro_alto": dh, "dinheiro_medio": (dl + dh) / 2, "indice": (dl + dh) / (nl + nh),
                       "pessoas_gap_mi": float(m["pessoas_gap_ct_mais_agua_mi"]), "comp_agua_rs_bi": round(ag, 2), "comp_coleta_rs_bi": round(co, 2),
                       "comp_tratamento_rs_bi": round(tr, 2)})
    with open(B / "dados/p4_demanda_x_funding_uf.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 7), gridspec_kw={"width_ratios": [1.35, 1]})
    mx = max(max(l["necessidade_alta"], l["dinheiro_alto"]) for l in linhas) * 1.08
    a.plot([0, mx], [0, mx], color="#888", ls="--", lw=1)
    a.text(mx * 0.70, mx * 0.74, "dinheiro = necessidade", color="#666", fontsize=8, rotation=38)
    for l in linhas:
        x, y = l["necessidade_media"], l["dinheiro_medio"]
        a.errorbar(x, y, xerr=[[x - l["necessidade_baixa"]], [l["necessidade_alta"] - x]], yerr=[[y - l["dinheiro_baixo"]], [l["dinheiro_alto"] - y]],
                   fmt="none", ecolor=COR[l["uf"]], alpha=0.45, lw=1.2, capsize=3)
        a.scatter(x, y, s=l["pessoas_gap_mi"] * 60, color=COR[l["uf"]], alpha=0.75, edgecolor="black", lw=0.6, zorder=5)
        a.annotate(f"{l['uf']}  {l['indice']:.2f}".replace(".", ","), (x, y), xytext=(8, 6), textcoords="offset points", fontsize=10, weight="bold")
    a.set_xlim(0, mx)
    a.set_ylim(0, mx)
    a.set_xlabel("Necessidade até 2033: água + coleta + tratamento de esgoto [R$ bi de 2024, ponto médio e faixa]", fontsize=9)
    a.set_ylabel("Dinheiro planejado 2026–2033 pelos compradores [R$ bi nominais, ponto médio e faixa]", fontsize=9)
    a.set_title("A · Demanda (mix) × funding por UF [est] — bolha = pessoas a ganhar água + coleta e tratamento; número = índice", fontsize=9.5,
                loc="left")
    a.grid(alpha=0.25)
    a.text(mx * 0.03, mx * 0.93, "acima da diagonal: dinheiro sobra\n(vai para tratamento, perdas e reposição)", fontsize=8, color="#1f77b4")
    a.text(mx * 0.55, mx * 0.08, "abaixo: demanda sem dinheiro\n(depende de contrato novo ou de execução)", fontsize=8, color="#d62728")
    ordem = sorted(linhas, key=lambda l: -(l["comp_agua_rs_bi"] + l["comp_coleta_rs_bi"] + l["comp_tratamento_rs_bi"]))
    ys = range(len(ordem))
    ag = [l["comp_agua_rs_bi"] for l in ordem]
    co = [l["comp_coleta_rs_bi"] for l in ordem]
    tr = [l["comp_tratamento_rs_bi"] for l in ordem]
    b.barh(ys, ag, color="#4e79a7", label="acesso à água")
    b.barh(ys, co, left=ag, color="#f28e2b", label="coleta de esgoto")
    b.barh(ys, tr, left=[x + y for x, y in zip(ag, co)], color="#e15759", label="tratamento do esgoto já coletado")
    for i, l in enumerate(ordem):
        t = l["comp_agua_rs_bi"] + l["comp_coleta_rs_bi"] + l["comp_tratamento_rs_bi"]
        b.text(t + 0.6, i, f"{t:.1f}".replace(".", ","), va="center", fontsize=8.5)
    b.set_yticks(list(ys))
    b.set_yticklabels([l["uf"] for l in ordem])
    b.invert_yaxis()
    b.set_xlabel("R$ bi de 2024, a R$ 7,8 mil por pessoa incorporada [est]", fontsize=9)
    b.set_title("B · De que é feita a necessidade de cada UF [est]", fontsize=9.5, loc="left")
    b.legend(fontsize=8, frameon=False, loc="lower right")
    fig.suptitle("[est] Necessidade de saneamento (água + coleta + tratamento) × dinheiro planejado 2026–2033, por UF [R$ bi]", fontsize=12.5,
                 x=0.01, ha="left")
    fig.text(0.01, 0.005, "Necessidade: P2 §6.3 (pessoas a ganhar × R$ 5,0–7,8 mil por pessoa; tratamento dos já coletados a 1/3). Dinheiro: P2 §6.2 (planos das "
             "operadoras, leilões e SINISA × 8 anos, por comprador). Pessoas: P1 (SINISA 2024 e projeção IBGE 2024). Apoio analítico; não é série publicada.",
             fontsize=7, color="#555")
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    out = B / "mapas/p4_demanda_x_funding_uf.png"
    fig.savefig(out, dpi=150)
    print(out)
    for l in linhas:
        print(l)


if __name__ == "__main__":
    main()
