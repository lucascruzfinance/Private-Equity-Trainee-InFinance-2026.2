"""P4 (Fase 29) - investimento TOTAL em agua e esgoto em 2026 em cada UF, aberto em PUBLICO x PRIVADO e AGUA x ESGOTO. [est]

Mesma conta de p4_investimento_total_uf.py (total realizado da UF em 2024 = prestadores + municipios + governo estadual, Painel Saneamento
Brasil/SINISA 2025; a parte de quem tem plano publicado e trocada pelo plano de 2026; o resto segue o ritmo de 2024 corrigido pelo IPCA),
so que para 2026 e com a natureza de quem investe:
  Privado: Sabesp (desestatizada em jul/2024), Corsan e Aguas do Rio (Aegea), Igua, Rio+ e Aguas do Brasil, PPPs de esgoto do ES, BRK,
           Aegea em SC e 'outras privadas' do SINISA (natureza 'Empresa privada').
  Publico: Sanepar, Cesan, Casan, Cedae (estaduais), autarquias, departamentos e empresas municipais (inclusive economia mista municipal,
           como Sanasa e Aguas de Joinville), investimento direto do governo estadual e das prefeituras.
  Copasa: privatizada em 16/06/2026 -> 2026 rateado por meses: 5,5/12 publico e 6,5/12 privado [premissa].
Agua x esgoto: igual a p4_investimento_agua_esgoto.py (plano publicado quando existe; senao a divisao realizada em 2024 pelo grupo).
Saida: dados/p4_investimento_2026_publico_privado.csv. Uso: python -I p4_investimento_2026_publico_privado.py"""
import csv, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p4_investimento_agua_esgoto as AE  # noqa: E402
import p4_investimento_total_uf as T  # noqa: E402

D = AE.D
UFS = AE.UFS
ANO = 2026
NAT_PLANO = {"Sabesp": "privado", "Copasa": "copasa", "Sanepar": "público", "Cesan": "público", "Casan": "público", "Corsan": "privado",
             "Águas do Rio": "privado", "Iguá Rio": "privado", "Rio+": "privado", "Cedae": "público", "Universaliza SP": "privado",
             "PPPs de esgoto da Cesan": "privado", "DMAE Porto Alegre": "privado"}
NAT_GRUPO_PRIV = {"outras privadas", "BRK", "Aegea", "Iguá", "Águas do Brasil"}   # demais grupos do resto = públicos
COPASA_PUB = 5.5 / 12


def main():
    serie = {r["uf"]: r for r in csv.DictReader(open(D / "p1_serie_uf.csv", encoding="utf-8")) if r["ano"] == "2024"}
    prest = defaultdict(float)
    for x in csv.DictReader(open(D / "p2_prestadores_uf.csv", encoding="utf-8")):
        prest[(x["uf"], x["servico"], x["grupo"])] += float(x["inv_2024_rs_mi"]) / 1000
    sin = defaultdict(float)
    for x in csv.DictReader(open(D / "sinisa_uf_longo.csv", encoding="utf-8")):
        if x["ano"] == "2024" and x["codigo"] in ("GFI2024", "GFI2124", "GFI2036", "GFI2136"):
            sin[(x["uf"], x["codigo"])] = float(x["valor"] or 0) / 1e9
    capex = {}
    for r in csv.DictReader(open(D / "demanda_tubo_uf_ano.csv", encoding="utf-8")):
        if int(r["ano"]) == ANO:
            capex[(r["uf"], r["comprador"], r["cenario"])] = float(r["capex_comprador_rs_bi_nominal"])
    fun = list(csv.DictReader(open(D / "p2_funding_uf.csv", encoding="utf-8")))
    ix = T.idx_nominal()[ANO]
    linhas = []
    for uf in UFS:
        mun24 = float(serie[uf]["inv_municipio_rs2024_mi"]) / 1000
        ag_p, es_p = sin[(uf, "GFI2024")], sin[(uf, "GFI2124")]
        planos = [x for x in fun if x["uf"] == uf and (T.chave_plano(x["comprador"]) or x["comprador"].startswith(T.NOVAS))]
        coberto = set()
        for x in planos:
            k = T.chave_plano(x["comprador"])
            if k:
                coberto.update(T.SUBST[k])
        # (a) planos e concessoes novas em 2026
        for x in planos:
            fat, _ = AE.regra(x["comprador"])
            if fat is None:
                ref = AE.REGRA[[k for k in AE.REGRA if x["comprador"].startswith(k)][0]][1]
                a = sum(prest[(uf, "água", g)] for g in ref)
                e = sum(prest[(uf, "esgoto", g)] for g in ref)
                fat = e / (a + e)
            nat = next(v for k, v in NAT_PLANO.items() if x["comprador"].startswith(k))
            vals = {c: capex[(uf, x["comprador"], c)] for c in ("bear", "base", "bull")}
            partes = [("público", COPASA_PUB), ("privado", 1 - COPASA_PUB)] if nat == "copasa" else [(nat, 1.0)]
            for n, w in partes:
                for sv, f in (("água", 1 - fat), ("esgoto", fat)):
                    linhas.append({"uf": uf, "quem": x["comprador"], "natureza": n, "servico": sv, "regra": "plano publicado (2026 do perfil do P3)",
                                   "valor_2024_rs_bi": "", **{f"rs_bi_2026_{c}": round(vals[c] * w * f, 4) for c in vals},
                                   "fonte": x["fonte"], "pct_esgoto_usado": round(fat * 100, 1)})
        # (b) o resto do estado no ritmo de 2024 (grupo a grupo), + estado e municipio diretos
        for (u, sv, g), v in prest.items():
            if u != uf or (sv, g) in coberto or v == 0:
                continue
            nat = "privado" if g in NAT_GRUPO_PRIV else "público"
            linhas.append({"uf": uf, "quem": f"{g} (ritmo de 2024)", "natureza": nat, "servico": sv, "regra": "ritmo de 2024 × IPCA 2025–26",
                           "valor_2024_rs_bi": round(v, 4), "rs_bi_2026_bear": round(v * ix * T.PISO_BAIXO, 4), "rs_bi_2026_base": round(v * ix, 4),
                           "rs_bi_2026_bull": round(v * ix * (1 + T.CRESC_ALTO) ** 2, 4),
                           "fonte": "SINISA 2025 (ref. 2024), base municipal, GFI2024/GFI2124 por prestador", "pct_esgoto_usado": ""})
        for sv, v, fonte in (("água", sin[(uf, "GFI2036")], "SINISA 2024 GFI2036 (governo estadual, água)"),
                             ("esgoto", sin[(uf, "GFI2136")], "SINISA 2024 GFI2136 (governo estadual, esgoto)"),
                             ("água", mun24 * ag_p / (ag_p + es_p), "Painel Saneamento Brasil 2024, investimento do município × fatia de água do prestador"),
                             ("esgoto", mun24 * es_p / (ag_p + es_p), "Painel Saneamento Brasil 2024, investimento do município × fatia de esgoto do prestador")):
            if v:
                linhas.append({"uf": uf, "quem": "governo estadual direto" if "GFI2" in fonte else "prefeituras (investimento direto)", "natureza": "público",
                               "servico": sv, "regra": "ritmo de 2024 × IPCA 2025–26", "valor_2024_rs_bi": round(v, 4),
                               "rs_bi_2026_bear": round(v * ix * T.PISO_BAIXO, 4), "rs_bi_2026_base": round(v * ix, 4),
                               "rs_bi_2026_bull": round(v * ix * (1 + T.CRESC_ALTO) ** 2, 4), "fonte": fonte, "pct_esgoto_usado": ""})
    with open(D / "p4_investimento_2026_publico_privado.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    # resumo
    for uf in UFS + ["7 UF"]:
        ls = [l for l in linhas if uf == "7 UF" or l["uf"] == uf]
        s = lambda n, sv, c="base": sum(l[f"rs_bi_2026_{c}"] for l in ls if l["natureza"] == n and l["servico"] == sv)  # noqa: E731
        tot = lambda c: sum(l[f"rs_bi_2026_{c}"] for l in ls)  # noqa: E731
        print(uf, "pub ag", round(s("público", "água"), 2), "pub es", round(s("público", "esgoto"), 2), "priv ag", round(s("privado", "água"), 2),
              "priv es", round(s("privado", "esgoto"), 2), "total", round(tot("base"), 2), "faixa", round(tot("bear"), 2), round(tot("bull"), 2),
              "ritmo24", round(sum(float(l["valor_2024_rs_bi"]) for l in ls if l["valor_2024_rs_bi"] != ""), 3))
    for l in linhas:
        if l["regra"].startswith("plano"):
            print(l["uf"], l["quem"][:35], l["natureza"], l["servico"], l["rs_bi_2026_base"], l["pct_esgoto_usado"])


if __name__ == "__main__":
    main()
