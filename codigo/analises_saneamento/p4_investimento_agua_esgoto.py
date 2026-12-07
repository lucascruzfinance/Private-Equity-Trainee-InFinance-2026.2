"""P4 (Fase 29) - investimento planejado em agua e esgoto nas 7 UF, por ano (2026-2035), dividido entre AGUA e ESGOTO. [est]

Passo 1 (P2 §6.2, dados/p2_funding_uf.csv): dinheiro de cada comprador em 2026-2033, faixa baixa e alta, R$ bi nominais, com a conta e
        a fonte na propria linha. Cenario base = ponto medio.
Passo 2 (P3, dados/demanda_tubo_uf_ano.csv): perfil anual de cada comprador (PERFIL em p3_demanda_tubo.py: Sabesp concentrada em
        2026-29; Universaliza SP a partir de 2027; DMAE-POA a partir de 2028; Copasa e Sanepar pelos planos anuais; o resto, plano).
        2034-35: SP e PR a 60% do nivel de 2033 (meta batida); as demais seguem no nivel de 2033 (prorrogacao ate 2040) [premissa].
Passo 3 (este script): fatia de ESGOTO de cada comprador, nesta ordem de preferencia:
   a) divisao publicada no plano: Sanepar R$ 6,7 bi de esgoto em R$ 13,1 bi (2026-30; Moody's Local 13/03/2026 e CNN); Aegea "80% do
      plano de R$ 45 bi ate 2033 em esgoto" (Exame 08/07/2025) para Aguas do Rio e Corsan; Cedae = producao de agua (Novo Guandu) = 0%;
      PPPs de esgoto do ES e DMAE-POA (R$ 3,2 bi para universalizar o esgoto) = 100%;
   b) senao, a divisao do investimento realizado em 2024 pelo mesmo grupo na mesma UF (SINISA 2025, ref. 2024, base municipal:
      GFI2024 agua x GFI2124 esgoto; dados/p2_prestadores_uf.csv).
Saidas: dados/p4_invest_agua_esgoto_comprador.csv e dados/p4_invest_agua_esgoto_ano.csv. Uso: python -I p4_investimento_agua_esgoto.py"""
import csv, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
ANOS = list(range(2026, 2036))

# (prefixo do comprador) -> (fatia de esgoto publicada, fonte)  | ou (None, [(uf, grupos SINISA)]) para usar o SINISA 2024
REGRA = {
    "Sabesp": (None, ["Sabesp"]),
    "Universaliza SP": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "outra economia mista (municipal)", "outras privadas", "BRK"]),
    "municipais e privadas fora da Sabesp": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "outra economia mista (municipal)", "outras privadas", "BRK"]),
    "Águas do Rio": (0.80, "Aegea: 80% do plano de R$ 45 bi até 2033 em esgoto (Exame, 08/07/2025)"),
    "Iguá Rio": (None, ["Iguá"]),
    "Rio+": (None, ["Águas do Brasil"]),
    "Cedae": (0.0, "Cedae: produção de água (Novo Guandu); Correio da Manhã, 08/2025"),
    "Prolagos, BRK Macaé, autarquias": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "outras privadas", "BRK", "outra economia mista (municipal)"]),
    "Copasa": (None, ["Copasa"]),
    "autarquias e privadas municipais (DMAE Uberlândia": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "outras privadas"]),
    "Cesan": (None, ["Cesan"]),
    "PPPs de esgoto da Cesan": (1.0, "PPPs de esgotamento sanitário (Governo do ES, 2025)"),
    "SAAEs e BRK Cachoeiro": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "BRK"]),
    "Sanepar": (6.7 / 13.1, "Sanepar: R$ 6,7 bi de esgoto no plano de R$ 13,1 bi de 2026-30 (Moody's Local 13/03/2026; CNN)"),
    "Paranaguá (Iguá) e autarquias": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "Iguá"]),
    "Casan": (None, ["Casan"]),
    "Águas de Joinville, SAMAEs": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "outras privadas", "BRK", "Aegea", "Sanepar+Casan", "outros"]),
    "Corsan": (0.80, "Aegea: 80% do plano de R$ 45 bi até 2033 em esgoto (Exame, 08/07/2025)"),
    "DMAE Porto Alegre": (1.0, "R$ 3,2 bi para universalizar o esgoto de POA (PMSB 2015 corrigido)"),
    "autarquias e privadas municipais (BRK Uruguaiana": (None, ["municipal (autarquia, prefeitura ou empresa pública)", "BRK", "outras privadas", "outros"]),
}


def regra(comp):
    for k, v in REGRA.items():
        if comp.startswith(k):
            return v
    raise KeyError(comp)


def main():
    inv = defaultdict(float)  # (uf, servico, grupo) -> R$ mi 2024
    for x in csv.DictReader(open(D / "p2_prestadores_uf.csv", encoding="utf-8")):
        inv[(x["uf"], x["servico"], x["grupo"])] += float(x["inv_2024_rs_mi"])
    capex = defaultdict(float)  # (uf, comprador, cen, ano) nominal
    vistos = set()
    for r in csv.DictReader(open(D / "demanda_tubo_uf_ano.csv", encoding="utf-8")):
        k = (r["uf"], r["comprador"], r["cenario"], int(r["ano"]))
        if k not in vistos:
            vistos.add(k)
            capex[k] = float(r["capex_comprador_rs_bi_nominal"])
    fun = list(csv.DictReader(open(D / "p2_funding_uf.csv", encoding="utf-8")))
    por_comp, por_ano = [], defaultdict(float)
    for x in fun:
        uf, comp = x["uf"], x["comprador"]
        fat, ref = regra(comp)
        if fat is None:
            ag = sum(inv[(uf, "água", g)] for g in ref)
            es = sum(inv[(uf, "esgoto", g)] for g in ref)
            fat = es / (ag + es)
            fonte = f"SINISA 2024: investimento do grupo em {uf} (água R$ {ag:,.0f} mi; esgoto R$ {es:,.0f} mi)".replace(",", ".")
        else:
            fonte = ref
        base = {y: capex[(uf, comp, "base", y)] for y in ANOS}
        por_comp.append({"uf": uf, "comprador": comp, "total_2026_33_baixo": float(x["rs_bi_2026_2033_baixo"]),
                         "total_2026_33_alto": float(x["rs_bi_2026_2033_alto"]),
                         "total_2026_33_base": round(sum(base[y] for y in ANOS if y <= 2033), 2),
                         "pct_esgoto": round(fat * 100, 1), "esgoto_2026_33_base": round(sum(base[y] for y in ANOS if y <= 2033) * fat, 2),
                         "agua_2026_33_base": round(sum(base[y] for y in ANOS if y <= 2033) * (1 - fat), 2),
                         "como_se_chegou_no_total": x["conta"], "fonte_do_total": x["fonte"], "fonte_da_divisao": fonte})
        for cen in ("bear", "base", "bull"):
            for y in ANOS:
                v = capex[(uf, comp, cen, y)]
                por_ano[(cen, "água", uf, y)] += v * (1 - fat)
                por_ano[(cen, "esgoto", uf, y)] += v * fat
    with open(D / "p4_invest_agua_esgoto_comprador.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(por_comp[0].keys()))
        w.writeheader()
        w.writerows(por_comp)
    linhas = []
    for cen in ("bear", "base", "bull"):
        for sv in ("água", "esgoto", "total"):
            for uf in UFS + ["7 UF"]:
                lin = {"cenario": cen, "servico": sv, "uf": uf}
                for y in ANOS:
                    ufs = UFS if uf == "7 UF" else [uf]
                    svs = ["água", "esgoto"] if sv == "total" else [sv]
                    lin[str(y)] = round(sum(por_ano[(cen, s, u, y)] for s in svs for u in ufs), 2)
                lin["2026_2033"] = round(sum(lin[str(y)] for y in ANOS if y <= 2033), 1)
                linhas.append(lin)
    with open(D / "p4_invest_agua_esgoto_ano.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    for c in por_comp:
        print(c["uf"], c["comprador"][:40], c["total_2026_33_base"], c["pct_esgoto"], c["fonte_da_divisao"][:90])
    for l in linhas:
        if l["uf"] == "7 UF":
            print(l["cenario"], l["servico"], [l[str(y)] for y in ANOS], l["2026_2033"])
    for l in linhas:
        if l["cenario"] == "base" and l["uf"] != "7 UF":
            print(l["servico"], l["uf"], l["2026_2033"])


if __name__ == "__main__":
    main()
