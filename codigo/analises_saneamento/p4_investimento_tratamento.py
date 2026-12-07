"""P4 (Fase 29) - quanto do investimento planejado em agua e esgoto nas 7 UF vai para TRATAMENTO (ETA = captacao e tratamento de agua;
ETE = tratamento de esgoto), 2026-2033, e a trajetoria anual 2026-2035. [est]

Total: dinheiro planejado por comprador (P2, dados/p2_funding_uf.csv; faixa baixa-alta, R$ bi nominais) e perfil anual do P3
(dados/demanda_tubo_uf_ano.csv, coluna capex_comprador_rs_bi_nominal; 2034-35 = premissa do P3).
Fatia de tratamento: capex por destino do SINISA 2024, base municipal (dados/p2_investimento_componentes_uf.csv) sobre o capex
CLASSIFICADO (sem 'outros'): ETA = GFI2027 (captacao e tratamento de agua); ETE = GFI2130 (tratamento de esgoto). Limite: SP e MG
classificam so 13% e 23% do capex; para SP a faixa usa tambem a fatia do Brasil (30,8%).
Ajuste do RJ: o plano da Cedae (R$ 4,0-5,5 bi, Novo Guandu) e producao de agua -> conta inteiro como ETA; o resto do RJ usa a fatia do SINISA.
Saida: dados/p4_investimento_tratamento_uf.csv. Uso: python -I p4_investimento_tratamento.py"""
import csv, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
BR_TRAT = (2183.797736900 + 2489.332879230) / ((14326.0127406 - 6275.11685244) + (13540.56828682 - 6440.72933253))  # SINISA 2024, BR


def main():
    comp = {x["uf"]: x for x in csv.DictReader(open(D / "p2_investimento_componentes_uf.csv", encoding="utf-8"))}
    lo, hi, ced = defaultdict(float), defaultdict(float), {}
    for x in csv.DictReader(open(D / "p2_funding_uf.csv", encoding="utf-8")):
        lo[x["uf"]] += float(x["rs_bi_2026_2033_baixo"])
        hi[x["uf"]] += float(x["rs_bi_2026_2033_alto"])
        if x["comprador"].startswith("Cedae"):
            ced = {"lo": float(x["rs_bi_2026_2033_baixo"]), "hi": float(x["rs_bi_2026_2033_alto"])}
    linhas = []
    for u in UFS:
        c = {k: float(v) for k, v in comp[u].items() if k != "uf"}
        cl = c["inv_agua_total_mi"] + c["inv_esg_total_mi"] - c["agua_outros_mi"] - c["esg_outros_mi"]
        eta, ete = c["agua_captacao_tratamento_mi"] / cl, c["esg_tratamento_mi"] / cl
        if u == "RJ":
            eta_lo, eta_hi = ced["lo"] + (lo[u] - ced["lo"]) * eta, ced["hi"] + (hi[u] - ced["hi"]) * eta
            ete_lo, ete_hi = (lo[u] - ced["lo"]) * ete, (hi[u] - ced["hi"]) * ete
        else:
            eta_lo, eta_hi, ete_lo, ete_hi = lo[u] * eta, hi[u] * eta, lo[u] * ete, hi[u] * ete
        nota = "fatia do capex classificado no SINISA 2024"
        if u == "SP":
            t_br_lo, t_br_hi = lo[u] * BR_TRAT, hi[u] * BR_TRAT
            nota = f"SP classifica só 12,7% do capex; com a fatia do Brasil ({BR_TRAT * 100:.1f}%) o tratamento seria {t_br_lo:.1f}–{t_br_hi:.1f}"
        if u == "RJ":
            nota = "Cedae (Novo Guandu) inteira como ETA; resto pela fatia do SINISA"
        linhas.append({"uf": u, "total_baixo": round(lo[u], 1), "total_alto": round(hi[u], 1), "pct_classificado": round(cl / (c["inv_agua_total_mi"] + c["inv_esg_total_mi"]) * 100, 1),
                       "pct_eta_sinisa": round(eta * 100, 1), "pct_ete_sinisa": round(ete * 100, 1), "eta_baixo": round(eta_lo, 1), "eta_alto": round(eta_hi, 1),
                       "ete_baixo": round(ete_lo, 1), "ete_alto": round(ete_hi, 1), "tratamento_baixo": round(eta_lo + ete_lo, 1),
                       "tratamento_alto": round(eta_hi + ete_hi, 1), "nota": nota})
    t = {k: round(sum(l[k] for l in linhas), 1) for k in ("total_baixo", "total_alto", "eta_baixo", "eta_alto", "ete_baixo", "ete_alto", "tratamento_baixo", "tratamento_alto")}
    t.update({"uf": "7 UF", "nota": f"fatia de tratamento no Brasil (SINISA 2024, capex classificado): {BR_TRAT * 100:.1f}%"})
    linhas.append(t)
    with open(D / "p4_investimento_tratamento_uf.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    for l in linhas:
        print(l)


if __name__ == "__main__":
    main()
