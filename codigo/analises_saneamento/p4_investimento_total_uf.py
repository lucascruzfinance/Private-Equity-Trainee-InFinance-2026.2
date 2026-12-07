"""P4 (Fase 29) - investimento TOTAL em agua e esgoto em cada UF (todos os prestadores + investimento direto do governo estadual e dos
municipios), 2026-2035, dividido entre agua e esgoto. [est]

Por que esta conta: somar planos de empresas nao garante cobrir o estado inteiro. Aqui o ponto de partida e o TOTAL REALIZADO em cada UF
em 2024 (Painel Saneamento Brasil/Instituto Trata Brasil, a partir do SINISA 2025: investimento do prestador + do municipio + do governo
estadual, R$ de 2024) e cada real desse total e projetado por UMA regra:
  1. Parte coberta por plano publicado: o investimento de 2024 dos grupos que tem plano (Sabesp, Copasa, Sanepar, Cesan, Casan, Corsan e
     Aguas do Rio/Aegea, Igua, Rio+/Aguas do Brasil, Cedae) sai do ritmo e entra o PLANO (P2, dados/p2_funding_uf.csv; perfil anual do
     P3, dados/demanda_tubo_uf_ano.csv).
  2. Todo o resto (autarquias, prefeituras, privadas pequenas, BRK, Aguas de Joinville, DMAE-POA ate a concessao, investimento direto do
     estado e dos municipios): RITMO de 2024 (SINISA), constante em termos reais e corrigido pelo IPCA (base); baixo = 90% do ritmo;
     alto = +5% real ao ano a partir de 2025 (abaixo dos +7,8-8,8% reais do Brasil em 2018-2024, Setor_Saneamento).
  3. Concessoes novas (incremento sobre o ritmo): Universaliza SP (a partir de 2027; risco de sobreposicao com o ritmo das autarquias
     dos 146 municipios, cuja lista nao temos - declarado), PPPs de esgoto do ES, DMAE-POA (a partir de 2028, liquido do ritmo do DMAE,
     R$ 84 mm em 2024, que deixa de existir).
Agua x esgoto: planos pela regra de p4_investimento_agua_esgoto.py; ritmo pela divisao realizada em 2024 pelo proprio grupo (SINISA);
estado por GFI2036 x GFI2136; municipio pela divisao do prestador na UF.
Conferencia: em 2024 a soma das partes = total realizado da UF. Comparacao: Itau BBA/Inter.B (R$ 40,3 bi/ano contratados e anunciados no
Brasil em 2026-2030) x fatia da UF no investimento dos prestadores do Brasil em 2024 (SINISA).
Saidas: dados/p4_investimento_total_uf_ano.csv e dados/p4_investimento_total_uf_resumo.csv. Uso: python -I p4_investimento_total_uf.py"""
import csv, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_investimento_agua_esgoto as AE  # noqa: E402

D = AE.D
UFS = AE.UFS
ANOS = list(range(2026, 2036))
IPCA = {2025: .0426, 2026: .0501, 2027: .0430, 2028: .0380, 2029: .0350, 2030: .0350, 2031: .0350, 2032: .0350, 2033: .0350, 2034: .0350,
        2035: .0350}  # 2025 = BCB SGS 433; 2026+ = premissa do motor da camada 2
CRESC_ALTO = .05
PISO_BAIXO = .90
# plano (prefixo do comprador no P2) -> grupos do SINISA 2024 cujo investimento ele substitui (servico, grupo)
SUBST = {
    "Sabesp": [("água", "Sabesp"), ("esgoto", "Sabesp")],
    "Copasa": [("água", "Copasa"), ("esgoto", "Copasa")],
    "Sanepar": [("água", "Sanepar"), ("esgoto", "Sanepar")],
    "Cesan": [("água", "Cesan"), ("esgoto", "Cesan")],
    "Casan": [("água", "Casan"), ("esgoto", "Casan")],
    "Corsan": [("água", "Aegea"), ("esgoto", "Aegea")],
    "Águas do Rio": [("água", "capital do RJ (Águas do Rio 1 e 4, Iguá, Rio+)"), ("água", "Aegea"), ("água", "Aegea+Cedae"),
                     ("água", "Aegea+Águas do Brasil"), ("esgoto", "Aegea+Iguá"), ("esgoto", "Aegea"), ("esgoto", "Aegea+Águas do Brasil")],
    "Iguá Rio": [("água", "Iguá"), ("esgoto", "Iguá")],
    "Rio+": [("água", "Águas do Brasil"), ("água", "Águas do Brasil+Cedae"), ("esgoto", "Águas do Brasil")],
    "Cedae": [("água", "Cedae"), ("esgoto", "Cedae")],
}
NOVAS = ("Universaliza SP", "PPPs de esgoto da Cesan", "DMAE Porto Alegre")
DMAE_2024 = (62.905 + 21.381) / 1000   # R$ bi, SINISA 2024 base municipal, Porto Alegre (agua, esgoto)
DMAE_AG = 62.905 / (62.905 + 21.381)


def chave_plano(comp):
    for k in SUBST:
        if comp.startswith(k):
            return k
    return None


def idx_nominal():
    i = {2024: 1.0}
    for y in range(2025, 2036):
        i[y] = i[y - 1] * (1 + IPCA[y])
    return i


def main():
    serie = {r["uf"]: r for r in csv.DictReader(open(D / "p1_serie_uf.csv", encoding="utf-8")) if r["ano"] == "2024"}
    prest = defaultdict(float)
    for x in csv.DictReader(open(D / "p2_prestadores_uf.csv", encoding="utf-8")):
        prest[(x["uf"], x["servico"], x["grupo"])] += float(x["inv_2024_rs_mi"]) / 1000
    sin = defaultdict(float)
    for x in csv.DictReader(open(D / "sinisa_uf_longo.csv", encoding="utf-8")):
        if x["ano"] == "2024" and x["codigo"] in ("GFI2024", "GFI2124", "GFI2036", "GFI2136"):
            sin[(x["uf"], x["codigo"])] = float(x["valor"] or 0) / 1e9
    capex = defaultdict(float)
    vistos = set()
    for r in csv.DictReader(open(D / "demanda_tubo_uf_ano.csv", encoding="utf-8")):
        k = (r["uf"], r["comprador"], r["cenario"], int(r["ano"]))
        if k not in vistos:
            vistos.add(k)
            capex[k] = float(r["capex_comprador_rs_bi_nominal"])
    fun = list(csv.DictReader(open(D / "p2_funding_uf.csv", encoding="utf-8")))
    ix = idx_nominal()
    out = defaultdict(float)       # (cen, uf, servico, componente, ano) -> R$ bi nominal
    resumo = []
    for uf in UFS:
        tot24 = float(serie[uf]["inv_total_rs2024_mi"]) / 1000
        mun24 = float(serie[uf]["inv_municipio_rs2024_mi"]) / 1000
        ag_p, es_p = sin[(uf, "GFI2024")], sin[(uf, "GFI2124")]
        est_ag, est_es = sin[(uf, "GFI2036")], sin[(uf, "GFI2136")]
        coberto = {"água": 0.0, "esgoto": 0.0}
        planos = [x for x in fun if x["uf"] == uf and chave_plano(x["comprador"])]
        for x in planos:
            for sv, g in SUBST[chave_plano(x["comprador"])]:
                coberto[sv] += prest[(uf, sv, g)]
        ritmo = {"água": ag_p - coberto["água"] + est_ag + mun24 * ag_p / (ag_p + es_p),
                 "esgoto": es_p - coberto["esgoto"] + est_es + mun24 * es_p / (ag_p + es_p)}
        soma24 = coberto["água"] + coberto["esgoto"] + ritmo["água"] + ritmo["esgoto"]
        # 1. planos
        for x in planos + [x for x in fun if x["uf"] == uf and x["comprador"].startswith(NOVAS)]:
            fat, _ = AE.regra(x["comprador"])
            if fat is None:
                ref = AE.REGRA[[k for k in AE.REGRA if x["comprador"].startswith(k)][0]][1]
                a = sum(prest[(uf, "água", g)] for g in ref)
                e = sum(prest[(uf, "esgoto", g)] for g in ref)
                fat = e / (a + e)
            comp = "plano publicado" if chave_plano(x["comprador"]) else "concessão nova (incremento)"
            for cen in ("bear", "base", "bull"):
                for y in ANOS:
                    v = capex[(uf, x["comprador"], cen, y)]
                    out[(cen, uf, "água", comp, y)] += v * (1 - fat)
                    out[(cen, uf, "esgoto", comp, y)] += v * fat
        # 2. ritmo do resto (inclui DMAE-POA, que sai a partir de 2028 quando a concessao entra)
        for cen in ("bear", "base", "bull"):
            for y in ANOS:
                f = {"bear": PISO_BAIXO, "base": 1.0, "bull": (1 + CRESC_ALTO) ** (y - 2024)}[cen]
                for sv in ("água", "esgoto"):
                    v = ritmo[sv] * f * ix[y]
                    if uf == "RS" and y >= 2028:
                        v -= DMAE_2024 * (DMAE_AG if sv == "água" else 1 - DMAE_AG) * f * ix[y]
                    out[(cen, uf, sv, "ritmo dos demais (SINISA 2024)", y)] += v
        resumo.append({"uf": uf, "realizado_2024_rs2024_bi": round(tot24, 3), "soma_das_partes_2024": round(soma24, 3),
                       "pct_2024_coberto_por_plano": round((coberto["água"] + coberto["esgoto"]) / tot24 * 100, 1),
                       "ritmo_agua_2024": round(ritmo["água"], 3), "ritmo_esgoto_2024": round(ritmo["esgoto"], 3),
                       "pct_prestador_br_2024": round((ag_p + es_p) / (sin[("BR", "GFI2024")] + sin[("BR", "GFI2124")]) * 100, 1)})
    linhas = []
    for cen in ("bear", "base", "bull"):
        for uf in UFS + ["7 UF"]:
            for sv in ("água", "esgoto", "total"):
                lin = {"cenario": cen, "uf": uf, "servico": sv}
                for y in ANOS:
                    ufs = UFS if uf == "7 UF" else [uf]
                    svs = ("água", "esgoto") if sv == "total" else (sv,)
                    lin[str(y)] = round(sum(v for (c, u, s, comp, a), v in out.items() if c == cen and u in ufs and s in svs and a == y), 2)
                lin["2026_2033"] = round(sum(lin[str(y)] for y in ANOS if y <= 2033), 1)
                linhas.append(lin)
    comp_lin = []
    for uf in UFS + ["7 UF"]:
        ufs = UFS if uf == "7 UF" else [uf]
        for comp in ("plano publicado", "concessão nova (incremento)", "ritmo dos demais (SINISA 2024)"):
            comp_lin.append({"uf": uf, "componente": comp, "base_2026_2033": round(sum(v for (c, u, s, cp, a), v in out.items()
                                                                                      if c == "base" and u in ufs and cp == comp and a <= 2033), 1)})
    for r in resumo:
        r["base_2026_2033"] = next(l["2026_2033"] for l in linhas if l["cenario"] == "base" and l["uf"] == r["uf"] and l["servico"] == "total")
        r["itau_implicito_2026_2030_por_ano"] = round(40.3 * r["pct_prestador_br_2024"] / 100, 2)
        r["nosso_2026_2030_por_ano"] = round(sum(next(l[str(y)] for l in linhas if l["cenario"] == "base" and l["uf"] == r["uf"] and l["servico"] == "total")
                                                 for y in range(2026, 2031)) / 5, 2)
    with open(D / "p4_investimento_total_uf_ano.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    with open(D / "p4_investimento_total_uf_resumo.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(resumo[0].keys()))
        w.writeheader()
        w.writerows(resumo)
    with open(D / "p4_investimento_total_uf_componentes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(comp_lin[0].keys()))
        w.writeheader()
        w.writerows(comp_lin)
    for r in resumo:
        print(r)
    for c in comp_lin:
        print(c)
    for l in linhas:
        if l["uf"] == "7 UF" or l["cenario"] == "base":
            print(l["cenario"], l["uf"], l["servico"], [l[str(y)] for y in ANOS], l["2026_2033"])


if __name__ == "__main__":
    main()
