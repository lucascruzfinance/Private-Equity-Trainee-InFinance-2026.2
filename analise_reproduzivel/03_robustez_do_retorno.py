"""03 · Robustez do retorno: o caso base testado contra execução parcial, atraso e múltiplo de saída.

Os cenários do deck variam o múltiplo de saída. Este script testa também a execução e o prazo das teses, usando o
modelo reduzido de `tigre_pe.retornos` (linear por tese, que reproduz exatamente o standalone e o caso InFinance).

Blocos:
    1. Contribuição de cada tese: a TIR com cada uma retirada, uma de cada vez.
    2. Execução uniforme × múltiplo de saída.
    3. Atraso de um e dois anos.
    4. Execução mínima para atingir a TIR-alvo, por múltiplo de saída.
    5. Monte Carlo com execução, atraso e múltiplo incertos.

As premissas da simulação e a TIR-alvo estão todas em `PREMISSAS` abaixo, para quem quiser trocá-las.

Uso:
    python analise_reproduzivel/03_robustez_do_retorno.py [caminho do .xlsx]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tigre_pe import carrega  # noqa: E402
from tigre_pe import retornos as R  # noqa: E402
from tigre_pe.modelo import TESES, XLSX_PADRAO  # noqa: E402
from tigre_pe.saida import grava_csv, pct, tabela  # noqa: E402

PREMISSAS = {
    # TIR de referência para "o deal ainda vale a pena": premissa ilustrativa, parametrizável
    "tir_alvo": 0.20,
    # bloco 2: frações de execução testadas (1,0 = como no deck)
    "execucoes": [0.0, 0.25, 0.5, 0.75, 1.0],
    # bloco 5: fração executada de cada tese ~ Beta(a, b), independentes. Beta(4, 2) tem média 0,67 e moda 0,75:
    # a hipótese é que um PE minoritário (2 de 6 assentos) entrega, em média, dois terços do plano
    "beta_execucao": (4.0, 2.0),
    # bloco 5: múltiplo de saída triangular entre o bear e o bull do próprio modelo (Deal e Retornos!L14:N14)
    "multiplo_triangular": None,   # None = (bear, base, bull) do modelo
    # bloco 5: atraso comum às três teses, em anos
    "prob_atraso": {0: 0.50, 1: 0.35, 2: 0.15},
    "n_cenarios": 20_000,
    "semente": 2026,
}


def main(xlsx: Path) -> int:
    m = carrega(xlsx)
    P = PREMISSAS
    cheio = {t: 1.0 for t in TESES}
    base_tir, base_moic = R.tir_cenario(m, cheio)
    sa_tir, _ = R.tir_cenario(m, {})
    mc = m.multiplos_cenario

    # 1. contribuição de cada tese
    linhas = []
    for t in TESES:
        tt, mm = R.tir_cenario(m, cheio | {t: 0.0})
        linhas.append((f"Sem a Tese {t}", pct(tt), f"{(tt - base_tir) * 100:+.1f}".replace(".", ",") + " p.p.", f"{mm:.2f}x".replace(".", ",")))
    linhas.append(("Nenhuma tese (standalone, mesmo preço)", pct(sa_tir), f"{(sa_tir - base_tir) * 100:+.1f}".replace(".", ",") + " p.p.", "—"))
    tabela(f"1 · Contribuição de cada tese: TIR com a tese retirada (base {pct(base_tir)}, {base_moic:.2f}x)".replace(".", ",", 1),
           ("Cenário", "TIR", "Δ contra a base", "MOIC"), linhas)

    # 2. execução uniforme × múltiplo
    mults = [mc["Bear"], mc["Base"], mc["Bull"]]
    grade = [[R.tir_cenario(m, {t: x for t in TESES}, multiplo=mu)[0] for mu in mults] for x in P["execucoes"]]
    tabela("2 · TIR por execução uniforme das três teses × múltiplo de saída",
           ["Execução"] + [f"{k} {v:.2f}x".replace(".", ",") for k, v in mc.items()],
           [[pct(x, 0)] + [pct(g) for g in linha] for x, linha in zip(P["execucoes"], grade)])
    grava_csv("robustez_execucao_x_multiplo.csv", ["execucao", "bear", "base", "bull"],
              [[x, *linha] for x, linha in zip(P["execucoes"], grade)])

    # 3. atraso
    linhas = []
    for d in (0, 1, 2):
        linhas.append([f"{d} ano(s)"] + [pct(R.tir_cenario(m, cheio, atraso=d, multiplo=mu)[0]) for mu in mults])
    tabela("3 · Teses 100% executadas, mas atrasadas (saída mantida em 2030)",
           ["Atraso"] + [f"{k}" for k in mc], linhas)

    # 4. execução mínima para a TIR-alvo
    linhas = []
    for d in (0, 1):
        linhas.append([f"atraso {d}"] + [
            (pct(x, 0) if (x := R.execucao_minima(m, P["tir_alvo"], d, mu)) is not None else "não atinge")
            for mu in mults])
    tabela(f"4 · Execução uniforme mínima para TIR ≥ {pct(P['tir_alvo'], 0)}", ["Caso"] + list(mc), linhas)

    # 5. Monte Carlo
    tri = P["multiplo_triangular"] or (mc["Bear"], mc["Base"], mc["Bull"])
    s = R.monte_carlo(m, P["n_cenarios"], P["beta_execucao"], tri, P["prob_atraso"], P["semente"])
    q = np.percentile(s["tir"], [5, 25, 50, 75, 95])
    tabela(f"5 · Monte Carlo ({P['n_cenarios']:,} cenários".replace(",", ".") + f", semente {P['semente']})",
           ("Estatística", "Valor"),
           [("TIR P5 · P25 · P50 · P75 · P95", " · ".join(pct(v, 1) for v in q)),
            ("TIR média", pct(float(s["tir"].mean()), 1)),
            (f"P(TIR < {pct(P['tir_alvo'], 0)})", pct(float((s["tir"] < P["tir_alvo"]).mean()), 1)),
            ("P(TIR < standalone de 16,4%)", pct(float((s["tir"] < sa_tir).mean()), 1)),
            ("P(TIR ≥ 25,4% do deck)", pct(float((s["tir"] >= base_tir).mean()), 1)),
            ("P(MOIC < 2,0x)", pct(float((s["moic"] < 2.0).mean()), 1)),
            ("MOIC P50", f"{np.median(s['moic']):.2f}x".replace(".", ","))])
    # quanto de cada fonte de incerteza explica a TIR (correlação de postos, simples e transparente)
    from scipy.stats import spearmanr  # import local: só este bloco precisa de scipy
    fontes = {"múltiplo de saída": s["multiplo"], "atraso": s["atraso"]} | {f"execução {t}": s[f"x_{t}"] for t in TESES}
    tabela("Sensibilidade da TIR a cada fonte de incerteza (correlação de Spearman)", ("Fonte", "ρ"),
           sorted(((k, f"{spearmanr(v, s['tir'])[0]:+.2f}".replace(".", ",")) for k, v in fontes.items()),
                  key=lambda r: -abs(float(r[1].replace(",", ".")))))
    grava_csv("monte_carlo.csv", ["tir", "moic", "multiplo", "atraso"] + [f"x_{t}" for t in TESES],
              np.column_stack([s["tir"], s["moic"], s["multiplo"], s["atraso"]] + [s[f"x_{t}"] for t in TESES]).tolist())
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else XLSX_PADRAO))
