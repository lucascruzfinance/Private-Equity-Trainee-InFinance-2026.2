"""P3 (Fase 29) - do capex ao tubo: toneladas de tubo por UF, comprador, ano, uso, material e faixa de diametro (2026-2035).

Tres contas que precisam conversar (roteiro de análise, bloco 3.1):
  A  top-down observada: capex do comprador (P2, dados/p2_funding_uf.csv) em R$ de 2024 x intensidade de PVC observada em 2024
     (133 kt de PVC de infraestrutura, IBPVC 2024 p.16 / R$ 27,9 bi investidos pelos prestadores no Brasil, SINISA 2025 ref. 2024
     GFI2024 + GFI2124). Faixa: 75% (parte dos 133 kt e drenagem, nao saneamento) a BNDES (132 kt no pico / R$ 22 bi/ano do
     cenario-base, BNDES Setorial 55, 2022, p.184 e p.193, corrigido para R$ de 2024 pelo IPCA).
  B  top-down BNDES: capex x 13,9% em tubulacao (R$ 36,8 bi / R$ 264 bi, p.184 e p.186) x fatia do PVC no valor da tubulacao
     [premissa 35-55%] / preco do tubo por kg nas licitacoes (Compras.gov.br, dados/licitacoes_saneamento_sse.csv).
  C  bottom-up: km de rede nova do gap do P1 (dados/p1_gap_fisico.csv) x cobertura do funding (P2) + reposicao (0,5% a 1,5% da
     rede de 2024 por ano) + ramais de esgoto, x kg/m do catalogo de infraestrutura da Tigre (2022) e mix de diametro [premissa].
Base do CSV = conta A. Tudo e [est]: tabela, nunca grafico.
Saidas em 05_analises_e_teses/teses/saneamento_sul_sudeste/dados/: demanda_tubo_uf_ano.csv, p3_reconciliacao_uf.csv,
p3_precos_licitacao.csv, p3_parametros.json. Uso: python -I p3_demanda_tubo.py"""
import csv, json, statistics as st, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
ANOS = list(range(2026, 2036))
ANOS_PLANO = list(range(2026, 2034))

# ----------------------------------------------------------------------------------------------- ancoras (fato)
KT_INFRA_2024 = 133.0          # IBPVC 2024 p.16 (PVC de infraestrutura, Brasil); Setor_demanda!C7
BNDES_PVC_PICO_KT = 132.0      # BNDES Setorial 55 (mar/2022) p.193, Figura 2
BNDES_PEAD_PICO_KT = 21.0
BNDES_FERRO_PICO_KT = 199.0
BNDES_CONCRETO_PICO_KT = 115.0
BNDES_CAPEX_ANO_BASE = 22.0    # R$ bi/ano, cenario-base 2021-2030 (p.184, nota 3)
BNDES_TUBULACAO_RS_BI = 36.8   # R$ bi 2022-2033 (p.186)
BNDES_CAPEX_TOTAL_RS_BI = 264.0  # R$ bi 2022-2033 (p.184)
BNDES_KM = 410_000             # km 2022-2033 (p.186)
IPCA = {2021: .1006, 2022: .0578, 2023: .0462, 2024: .0483, 2025: .0426}   # BCB SGS 433, acumulado no ano
# IPCA projetado: o mesmo do motor da camada 2 (codigo/analises_t3/modelo_camada2_t3.py, premissa 'ipca')
IPCA_PROJ = {2026: .0501, 2027: .0430, 2028: .0380, 2029: .0350, 2030: .0350, 2031: .0350, 2032: .0350, 2033: .0350,
             2034: .0350, 2035: .0350}
DEDUCOES = 1 - 4928.5 / 6205.331  # receita bruta -> liquida da Tigre em 2025 (DFP 2025): 20,6%

# kg por metro (tubo de 6 m), catalogo de infraestrutura da Tigre 2022 (fontes/catalogos/tigre_catalogo_infraestrutura_2022.pdf)
KG_M = {("PBA15", 50): 5.460 / 6, ("PBA15", 75): 10.948 / 6, ("PBA15", 100): 18.463 / 6,
        ("DEFoFo", 100): 15.119 / 6, ("DEFoFo", 150): 30.670 / 6, ("DEFoFo", 200): 52.752 / 6, ("DEFoFo", 250): 79.112 / 6,
        ("DEFoFo", 300): 112.389 / 6, ("DEFoFo", 400): 194.226 / 6, ("DEFoFo", 500): 298.260 / 6,
        ("Coletor", 100): 8.049 / 6, ("Coletor", 150): 16.710 / 6, ("Coletor", 200): 26.698 / 6, ("Coletor", 250): 44.777 / 6,
        ("Coletor", 300): 71.483 / 6, ("Coletor", 350): 91.380 / 6, ("Coletor", 400): 112.634 / 6}
KG_M_LICIT = {("Coletor esgoto PVC", dn): KG_M[("Coletor", dn)] for dn in (150, 200, 250, 300, 350, 400)}
KG_M_LICIT.update({("DEFoFo", dn): KG_M[("DEFoFo", dn)] for dn in (100, 150, 200, 250, 300)})
KG_M_LICIT.update({("PBA", dn): KG_M[("PBA15", dn)] for dn in (50, 75, 100)})

# ----------------------------------------------------------------------------------------------- premissas [est]
# mix de diametro por uso (fracao dos km), faixa de diametro do CSV. NBR 12218 (distribuicao, DN minimo 50) e NBR 9649 (coletor,
# DN minimo 100; na pratica DN 150): o grosso da rede e de diametro pequeno.
MIX = {
    "distribuição de água": [(("PBA15", 50), .35, "DN ≤100"), (("PBA15", 75), .25, "DN ≤100"), (("PBA15", 100), .20, "DN ≤100"),
                             (("DEFoFo", 150), .10, "DN 150"), (("DEFoFo", 200), .06, "DN 200–300"), (("DEFoFo", 300), .04, "DN 200–300")],
    "coleta de esgoto": [(("Coletor", 150), .65, "DN 150"), (("Coletor", 200), .20, "DN 200–300"), (("Coletor", 250), .07, "DN 200–300"),
                         (("Coletor", 300), .05, "DN 200–300"), (("Coletor", 400), .03, "DN 350–500")],
    "ramal de esgoto": [(("Coletor", 100), 1.0, "DN ≤100")],
}
M_RAMAL_ESGOTO = 6.0        # m de tubo DN 100 por ligacao de esgoto, da rede ate a caixa no passeio [premissa]
REPOS_LO, REPOS_HI = .005, .015   # reposicao anual sobre a rede de 2024: piso observado [premissa] e regime de vida util (P1)
FATIA_PVC_VALOR = (.35, .45, .55)  # fatia do PVC no valor da tubulacao (conta B) [premissa]
INTENS_FATOR_LO = .75       # parte dos 133 kt e drenagem e outros usos de infraestrutura [premissa]
POS_META = {"SP": .6, "PR": .6}  # 2034-35: UF que bate a meta cai para 60% do capex de 2033 [premissa]; as demais seguem (prorrogacao ate 2040)

# perfil de desembolso 2026-2033 por comprador (pesos; normalizados ao total do P2). Fontes no P2 §6.2 e nas fichas.
PERFIL = {
    "Sabesp": [20, 14, 10, 8, 5, 5, 5, 5],                       # ~R$ 20 bi em 2026; pico de canteiros no fim de 2027; 2030-33 a ~R$ 5-6 bi
    "Universaliza SP": [0, .5, 1, 1.5, 1.5, 1.5, 1.5, 1.5],       # leilao no 2S26; obra a partir de 2027
    "Copasa": [3.1, 3.9, 4.8, 4.7, 4.5, 4, 4, 4],                 # plano 2026-30 (3,1+3,9+4,8+4,7+4,5)
    "Sanepar": [2.6, 2.4, 2.2, 3.0, 2.9, 2.8, 2.8, 2.8],          # plano 2026-30 (Moody's Local p.4-5)
    "DMAE Porto Alegre": [0, 0, 1, 1, 1, 1, 1, 1],                # leilao previsto no 1S27
}


def perfil_de(comprador):
    for k, v in PERFIL.items():
        if comprador.startswith(k):
            return v
    return [1] * 8


def le(nome):
    return list(csv.DictReader(open(D / nome, encoding="utf-8")))


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def kgm(uso):
    return sum(KG_M[k] * w for k, w, _ in MIX[uso])


def deflator_2024():
    """Fator para levar R$ nominais do ano y a R$ de 2024."""
    idx = {2024: 1.0, 2025: 1 + IPCA[2025]}
    for y in range(2026, 2036):
        idx[y] = idx[y - 1] * (1 + IPCA_PROJ[y])
    return {y: 1 / v for y, v in idx.items()}


def precos_licitacao():
    """R$/kg (preco bruto pago pelo orgao) por familia, regiao e ano; Tigre x outros."""
    linhas, por = [], defaultdict(list)
    for r in csv.DictReader(open(D / "licitacoes_saneamento_sse.csv", encoding="utf-8")):
        k = (r["familia"], int(r["dn_mm"]))
        if k not in KG_M_LICIT:
            continue
        pk = float(r["preco_por_metro"]) / KG_M_LICIT[k]
        if not 3 < pk < 80:   # descarta erro de unidade (preco por barra lido como metro e vice-versa)
            continue
        reg = "Sul/Sudeste" if r["uf"] in UFS else "demais UFs"
        ano = r["data_compra"][:4]
        quem = "Tigre" if r["marca"] == "Tigre" else "outros"
        for chave in [(r["familia"], reg, "todos", "todos"), (r["familia"], reg, ano, "todos"), ("TODAS", reg, ano, "todos"),
                      ("TODAS", reg, "todos", "todos"), (r["familia"], reg, "todos", quem), ("TODAS", reg, "todos", quem)]:
            por[chave].append(pk)
    for (fam, reg, ano, quem), v in sorted(por.items()):
        linhas.append({"familia": fam, "regiao": reg, "ano": ano, "fornecedor": quem, "n": len(v),
                       "rs_kg_mediana": round(st.median(v), 2), "rs_kg_p25": round(st.quantiles(v, n=4)[0], 2) if len(v) > 3 else "",
                       "rs_kg_p75": round(st.quantiles(v, n=4)[2], 2) if len(v) > 3 else ""})
    return linhas, por


def main():
    gap = {x["uf"]: x for x in le("p1_gap_fisico.csv")}
    comp = {x["uf"]: x for x in le("p2_investimento_componentes_uf.csv")}
    mat = {x["uf"]: x for x in le("p2_matriz_uf.csv")}
    fun = le("p2_funding_uf.csv")
    sin, sinc = defaultdict(float), defaultdict(float)
    for x in le("sinisa_uf_longo.csv"):
        if x["ano"] == "2024" and x["codigo"].startswith("GFI2"):
            sinc[f"{x['uf']}|{x['codigo']}"] = f(x["valor"]) / 1e9
        if x["ano"] == "2024" and x["codigo"] in ("GFI2024", "GFI2124"):
            sin[x["uf"]] += f(x["valor"]) / 1e9
    inv_br = sin["BR"]
    inv_7 = sum(sin[u] for u in UFS)
    defl = deflator_2024()
    ipca_21_24 = (1 + IPCA[2022]) * (1 + IPCA[2023]) * (1 + IPCA[2024])
    intens = {"base": KT_INFRA_2024 / inv_br}
    intens["bear"] = intens["base"] * INTENS_FATOR_LO
    intens["bull"] = BNDES_PVC_PICO_KT / (BNDES_CAPEX_ANO_BASE * ipca_21_24)

    plin, por = precos_licitacao()
    rs_kg_sse = st.median(por[("TODAS", "Sul/Sudeste", "2025", "todos")] + por[("TODAS", "Sul/Sudeste", "2026", "todos")])
    rs_kg_liq = rs_kg_sse * (1 - DEDUCOES)

    # -------- capex por comprador e ano (nominal), bear/base/bull
    capex = []  # (uf, comprador, ano, cenario, nominal_bi, real2024_bi)
    for x in fun:
        lo, hi = f(x["rs_bi_2026_2033_baixo"]), f(x["rs_bi_2026_2033_alto"])
        p = perfil_de(x["comprador"])
        s = sum(p)
        for cen, tot in (("bear", lo), ("base", (lo + hi) / 2), ("bull", hi)):
            serie = {y: tot * p[i] / s for i, y in enumerate(ANOS_PLANO)}
            fator_pos = POS_META.get(x["uf"], 1.0)
            for y in (2034, 2035):
                serie[y] = serie[2033] * fator_pos * (1 + IPCA_PROJ[y]) ** (y - 2033)
            for y in ANOS:
                capex.append((x["uf"], x["comprador"], y, cen, serie[y], serie[y] * defl[y]))

    # -------- divisao por uso (fatia classificada do SINISA 2024, base municipal) e ramal bottom-up
    uso_w = {}
    for uf in UFS:
        c = comp[uf]
        w = {"distribuição de água": f(c["agua_distrib_ampliacao_mi"]), "coleta de esgoto": f(c["esg_coleta_ampliacao_mi"]),
             "reposição de rede": f(c["agua_distrib_reposicao_mi"]) + f(c["esg_coleta_reposicao_mi"])}
        t = sum(w.values())
        uso_w[uf] = {k: v / t for k, v in w.items()}
        rep_ag = f(c["agua_distrib_reposicao_mi"]) / max(f(c["agua_distrib_reposicao_mi"]) + f(c["esg_coleta_reposicao_mi"]), 1e-9)
        uso_w[uf]["_rep_agua"] = rep_ag
    ramal_kt_ano = {uf: f(gap[uf]["ligacoes_novas_esgoto_est"]) * M_RAMAL_ESGOTO * kgm("ramal de esgoto") / 1e6
                    * min(1.0, f(mat[uf]["indice_cobertura_funding"])) / len(ANOS_PLANO) for uf in UFS}  # kt/ano 2026-33

    # ajuste por UF: a intensidade de 2024 e nacional; cada UF a corrige pela fatia de rede no capex classificado (SINISA 2024)
    # contra a do Brasil (rede de distribuicao + coleta / capex classificado). UF que gasta mais em ETE e captacao leva menos tubo por real.
    br_rede = (sinc["BR|GFI2030"] + sinc["BR|GFI2127"]) / (sinc["BR|GFI2024"] - sinc["BR|GFI2031"] + sinc["BR|GFI2124"] - sinc["BR|GFI2131"])
    aj = {uf: f(comp[uf]["pct_rede_no_classificado"]) / 100 / br_rede for uf in UFS}
    out = []
    tot_uf = defaultdict(float)  # (uf, ano, cen) -> kt PVC
    for uf, comprador, y, cen, nom, real in capex:
        kt = real * intens[cen] * aj[uf]
        tot_uf[(uf, y, cen)] += kt
        out.append([uf, comprador, y, cen, nom, real, kt])
    linhas = []
    for uf, comprador, y, cen, nom, real, kt in out:
        part = kt / tot_uf[(uf, y, cen)] if tot_uf[(uf, y, cen)] else 0
        ram = ramal_kt_ano[uf] * part if y <= 2033 else 0.0
        ram = min(ram, .5 * kt * uso_w[uf]["coleta de esgoto"])
        base_usos = {k: kt * v for k, v in uso_w[uf].items() if not k.startswith("_")}
        base_usos["coleta de esgoto"] -= ram
        base_usos["ramal de esgoto"] = ram
        for uso, ktu in base_usos.items():
            if ktu <= 0:
                continue
            if uso == "reposição de rede":
                ra = uso_w[uf]["_rep_agua"]
                partes = [("distribuição de água", ktu * ra), ("coleta de esgoto", ktu * (1 - ra))]
            else:
                partes = [(uso, ktu)]
            for mix_uso, ktp in partes:
                km_tot = ktp * 1e6 / kgm(mix_uso) / 1000
                for (fam, dn), w, faixa in MIX[mix_uso]:
                    km = km_tot * w
                    kt_f = km * 1000 * KG_M[(fam, dn)] / 1e6
                    linhas.append({"uf": uf, "comprador": comprador, "ano": y, "cenario": cen, "uso": uso, "material": "PVC",
                                   "faixa_dn": faixa, "km": round(km, 2), "kt": round(kt_f, 4),
                                   "rs_mm_bruto": round(kt_f * rs_kg_sse, 3),
                                   "capex_comprador_rs_bi_nominal": round(nom, 4), "capex_comprador_rs_bi_2024": round(real, 4)})
        for mat_nome, razao, faixa in (("PEAD", BNDES_PEAD_PICO_KT, "todas"), ("ferro fundido", BNDES_FERRO_PICO_KT, "DN ≥ 150, adução e recalque"),
                                       ("concreto", BNDES_CONCRETO_PICO_KT, "DN > 500")):
            linhas.append({"uf": uf, "comprador": comprador, "ano": y, "cenario": cen, "uso": "todos (proporção do pico BNDES)",
                           "material": mat_nome, "faixa_dn": faixa, "km": "", "kt": round(kt * razao / BNDES_PVC_PICO_KT, 4),
                           "rs_mm_bruto": "", "capex_comprador_rs_bi_nominal": round(nom, 4), "capex_comprador_rs_bi_2024": round(real, 4)})
    campos = list(linhas[0].keys())
    with open(D / "demanda_tubo_uf_ano.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)
    with open(D / "p3_precos_licitacao.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(plin[0].keys()))
        w.writeheader()
        w.writerows(plin)

    # -------- reconciliacao por UF (media anual 2026-2033, kt de PVC)
    rec = []
    kg_ag, kg_es = kgm("distribuição de água"), kgm("coleta de esgoto")
    for uf in UFS:
        g = gap[uf]
        a = {c: sum(tot_uf[(uf, y, c)] for y in ANOS_PLANO) / 8 for c in ("bear", "base", "bull")}
        cap_med = sum(r[5] for r in capex if r[0] == uf and r[3] == "base" and r[2] in ANOS_PLANO) / 8
        b = [aj[uf] * cap_med * BNDES_TUBULACAO_RS_BI / BNDES_CAPEX_TOTAL_RS_BI * fp / (rs_kg_sse * defl[2025]) * 1000 for fp in FATIA_PVC_VALOR]
        cov = min(1.0, f(mat[uf]["indice_cobertura_funding"]))
        exp_km_ano = (f(g["km_rede_nova_agua_est"]) + f(g["km_rede_nova_esgoto_est"])) / 9 * cov
        exp_kt = (f(g["km_rede_nova_agua_est"]) * kg_ag + f(g["km_rede_nova_esgoto_est"]) * kg_es) / 9 * cov / 1000
        rede = f(g["km_rede_agua_2024"]) * kg_ag + f(g["km_rede_esgoto_2024"]) * kg_es  # t por km somados -> kg/m x km
        c_lo = exp_kt + REPOS_LO * rede / 1000 + ramal_kt_ano[uf]
        c_hi = (f(g["km_rede_nova_agua_est"]) * kg_ag + f(g["km_rede_nova_esgoto_est"]) * kg_es) / 9 / 1000 \
            + REPOS_HI * rede / 1000 + ramal_kt_ano[uf] / max(cov, 1e-9)
        hist_kt = (f(g["km_por_ano_historico_agua_2012_2022"]) * kg_ag + f(g["km_por_ano_historico_esgoto_2012_2022"]) * kg_es) / 1000
        rec.append({"uf": uf, "inv_prestador_2024_rs_bi": round(sin[uf], 3), "kt_2024_intensidade": round(sin[uf] * intens["base"] * aj[uf], 1), "ajuste_rede": round(aj[uf], 3),
                    "A_bear": round(a["bear"], 1), "A_base": round(a["base"], 1), "A_bull": round(a["bull"], 1),
                    "B_lo": round(b[0], 1), "B_mid": round(b[1], 1), "B_hi": round(b[2], 1),
                    "C_lo": round(c_lo, 1), "C_hi": round(c_hi, 1), "km_ano_expansao_financiada": round(exp_km_ano, 0),
                    "kt_ano_ramal_esgoto": round(ramal_kt_ano[uf], 2), "kt_ano_historico_km_snis_2012_2022": round(hist_kt, 1),
                    "capex_medio_2026_2033_rs2024_bi": round(cap_med, 2)})
    tot = {k: round(sum(r[k] for r in rec if isinstance(r[k], float)), 1) for k in rec[0] if k != "uf"}
    tot["uf"] = "7 UF"
    rec.append(tot)
    with open(D / "p3_reconciliacao_uf.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rec[0].keys()))
        w.writeheader()
        w.writerows(rec)

    par = {"kt_infra_2024": KT_INFRA_2024, "inv_prestadores_br_2024_rs_bi": round(inv_br, 3), "inv_prestadores_7uf_2024_rs_bi": round(inv_7, 3),
           "pct_7uf_no_br": round(inv_7 / inv_br * 100, 1), "rede_no_classificado_br_pct": round(br_rede * 100, 1), "intensidade_kt_por_rs_bi_2024": {k: round(v, 3) for k, v in intens.items()},
           "bndes_tubulacao_pct_capex": round(BNDES_TUBULACAO_RS_BI / BNDES_CAPEX_TOTAL_RS_BI * 100, 1),
           "bndes_rs_por_m_tubulacao_2021": round(BNDES_TUBULACAO_RS_BI * 1e9 / BNDES_KM, 0),
           "rs_kg_bruto_sse_2025_2026": round(rs_kg_sse, 2), "deducoes_receita_tigre_2025_pct": round(DEDUCOES * 100, 1),
           "rs_kg_liquido_sse": round(rs_kg_liq, 2), "kg_m_distribuicao": round(kg_ag, 3), "kg_m_coleta": round(kg_es, 3),
           "kg_m_ramal": round(kgm("ramal de esgoto"), 3), "m_ramal": M_RAMAL_ESGOTO, "ipca_21_24": round(ipca_21_24, 4),
           "deflator_2024": {y: round(v, 4) for y, v in deflator_2024().items()}}
    for c in ("bear", "base", "bull"):
        par[f"kt_7uf_{c}_por_ano"] = {y: round(sum(tot_uf[(u, y, c)] for u in UFS), 1) for y in ANOS}
        par[f"kt_7uf_{c}_2026_2033"] = round(sum(tot_uf[(u, y, c)] for u in UFS for y in ANOS_PLANO), 0)
    json.dump(par, open(D / "p3_parametros.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in par.items() if "por_ano" not in k and k != "deflator_2024"}, ensure_ascii=False, indent=0))
    print("por ano base:", par["kt_7uf_base_por_ano"])
    for r in rec:
        print(r)


if __name__ == "__main__":
    main()
