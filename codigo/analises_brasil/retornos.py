# -*- coding: utf-8 -*-
"""Caso do patrocinador: EBITDA com as tres teses, desalavancagem, TIR e MOIC.
Acrescenta os blocos de retorno ao cenarios.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *

BI = 1e6
with open("cenarios.json", encoding="utf-8") as f:
    OUT = json.load(f)

w_rec = OUT["wacc_recomendado"]["wacc"]
br_prop = receita_brasil(REAL_PROP)
br_arq = receita_brasil(REAL_ARQ)

# ---------- incremento da tese Brasil ----------
# share com a tese (Ganho Share Brasil, leitura relativa) com haircut no fator India-Brasil
MC = 1 - 0.435 - 475900./4928547.        # margem de contribuicao sobre o preco
CORTE = 0.06
GANHO_REL, REACAO = 0.222, 0.20

def shares_tese(haircut=0.65):
    g = GANHO_REL*haircut
    sh = {k: [] for k in SHARE_EX}
    for i, ano in enumerate(ANOS):
        for k in SHARE_EX:
            if k in ("sane", "incorp"):
                if ano == 2026:
                    v = SHARE_EX[k]
                elif ano == 2027:
                    v = SHARE_EX[k]*(1+g)
                else:
                    pico = SHARE_EX[k]*(1+g)
                    v = SHARE_EX[k] + (pico-SHARE_EX[k])*(1-REACAO)**(ano-2027)
            else:
                v = SHARE_EX[k]
            sh[k].append(v)
    return sh

def mercado_tigre(i, drv, sh):
    """receita da Tigre no driver drv no ano indice i, com o share sh."""
    ano = ANOS[i]; acc = ipca_acum(ano)
    if drv == "sane":
        m = sum(SANEAMENTO[rg][i] for rg in SANEAMENTO)
    else:
        m = sum(BASE_MERC[drv]*p*((1+REAL_PROP[drv][rg])**(i+1)) for rg, p in PESOS[drv].items())*acc
    return m*INTENS[drv]*sh

def inc_brasil_de(haircut, mc):
    sh = shares_tese(haircut)
    inc, cus = [], []
    for i, ano in enumerate(ANOS):
        extra = 0.; base_mkt = 0.
        for drv in ("sane", "incorp"):
            rb = mercado_tigre(i, drv, SHARE_EX[drv])
            rt = mercado_tigre(i, drv, sh[drv][i])
            extra += rt - rb
            base_mkt += rt
        corte = CORTE*base_mkt if ano >= 2027 else 0.   # o corte persiste enquanto o share esta elevado
        inc.append(extra*mc - corte)                    # o corte cai direto no lucro bruto
        cus.append(corte)
    return inc, cus

HAIRCUT_BASE = 0.65
sh_t = shares_tese(HAIRCUT_BASE)
inc_brasil, custo_corte = inc_brasil_de(HAIRCUT_BASE, MC)

# grade: valor da tese Brasil em 2030 por margem de contribuicao x haircut
OUT["grade_brasil"] = []
for mc in (0.278, 0.408, MC):
    linha = {"mc": mc, "cels": []}
    for hc in (0.5, 0.65, 0.8, 1.0):
        ib, _ = inc_brasil_de(hc, mc)
        linha["cels"].append(dict(haircut=hc, inc2030=ib[4], inc2035=ib[9],
                                  be=CORTE/(mc-CORTE) if mc > CORTE else None,
                                  dv=GANHO_REL*hc))
    OUT["grade_brasil"].append(linha)

# ---------- EUA e LATAM (abas do proprio arquivo) ----------
INC_EUA = [0., 25374.8, 52808.9, 81958.3, 84790.9, 87874.5, 90894.7, 94179.8, 96534.2, 98947.6]
INC_LATAM = [0.] + [15000.]*9

extra = [inc_brasil[i] + INC_EUA[i] + INC_LATAM[i] for i in range(10)]
OUT["tese_componentes"] = dict(brasil=inc_brasil, eua=INC_EUA, latam=INC_LATAM,
                               custo_corte=custo_corte, mc=MC, haircut=0.65,
                               share_sane=sh_t["sane"], share_incorp=sh_t["incorp"])

tese = rodar("resina", receita_br=br_prop, wacc=w_rec, convencao="corrigida", ebitda_extra=extra)
base = rodar("resina", receita_br=br_prop, wacc=w_rec, convencao="corrigida")
OUT["ev_so_eua_latam"] = rodar("resina", receita_br=br_prop, wacc=w_rec, convencao="corrigida",
      ebitda_extra=[INC_EUA[i]+INC_LATAM[i] for i in range(10)])["ev"]/BI
OUT["ev_so_brasil"] = rodar("resina", receita_br=br_prop, wacc=w_rec, convencao="corrigida",
      ebitda_extra=inc_brasil)["ev"]/BI
OUT["ev_com_tese"] = tese["ev"]/BI
OUT["ev_sem_tese"] = base["ev"]/BI
OUT["tese_anos"] = {a: dict(ebitda=tese["anos"][a]["ebitda"], ll=tese["anos"][a]["ll"],
                            fcff=tese["anos"][a]["fcff"], capex=tese["anos"][a]["capex"],
                            dwc=tese["anos"][a]["dwc"], da=tese["anos"][a]["da"],
                            ebit=tese["anos"][a]["ebit"]) for a in ANOS}

# ---------- desalavancagem do patrocinador ----------
def trajetoria(res, kd=0.1205, nd0=933500.):
    nd = {2025: nd0}
    for a in ANOS:
        x = res["anos"][a]
        juros = kd*max(nd[a-1], 0.)
        lair = x["ebit"] + (-juros)
        jcp = 0.
        ir = max(0., lair)*0.34
        fcfe = x["ebit"] - juros - ir + x["da"] - x["capex"] - x["dwc"]
        nd[a] = nd[a-1] - fcfe
    return nd

nd_tese = trajetoria(tese)
nd_base = trajetoria(base)
OUT["nd_tese"] = {str(k): v for k, v in nd_tese.items()}
OUT["nd_base"] = {str(k): v for k, v in nd_base.items()}

def matriz(res, nd, entradas=(4.00, 4.34, 5.00), anos=(2029, 2030, 2031), mults=(4.5, 5.3, 6.0)):
    linhas = []
    for e in entradas:
        eq_in = e - nd[2026]/BI
        cels = {}
        for sa in anos:
            for m in mults:
                eq_out = m*res["anos"][sa]["ebitda"]/BI - nd[sa]/BI
                moic = eq_out/eq_in
                tir = moic**(1./(sa-2026)) - 1 if moic > 0 else None
                cels["%d_%.1f" % (sa, m)] = dict(moic=moic, tir=tir, eq_out=eq_out)
        linhas.append(dict(entrada=e, eq_in=eq_in, cels=cels))
    return linhas

OUT["retornos"] = matriz(tese, nd_tese)
OUT["retornos_sem_tese"] = matriz(base, nd_base, entradas=(4.34,))
OUT["ebitda_tese"] = {a: tese["anos"][a]["ebitda"] for a in ANOS}
OUT["ebitda_base_sponsor"] = {a: base["anos"][a]["ebitda"] for a in ANOS}

# ---------- atribuicao do ganho de equity ----------
e_ref, sa, mult = 4.34, 2030, 5.3
eq_in = e_ref - nd_tese[2026]/BI
eb26, eb30 = tese["anos"][2026]["ebitda"]/BI, tese["anos"][2030]["ebitda"]/BI
mult_entrada = e_ref/0.818439          # referencia: EBITDA de 2025, como na ancora da Advent
ganho_ebitda = (eb30-eb26)*mult_entrada
ganho_mult = (mult-mult_entrada)*eb30
ganho_div = (nd_tese[2026]-nd_tese[sa])/BI
ciclo = (base["anos"][2030]["ebitda"]-base["anos"][2026]["ebitda"])/BI*mult_entrada
OUT["atribuicao"] = dict(eq_in=eq_in, eq_out=mult*eb30-nd_tese[sa]/BI,
                         ebitda=ganho_ebitda, multiplo=ganho_mult, desalavancagem=ganho_div,
                         ciclo=ciclo, tese=ganho_ebitda-ciclo, mult_entrada=mult_entrada)

# ---------- football field ----------
OUT["football"] = [
 dict(barra="DCF corrigido (bear - base - bull)", lo=OUT["bear"], hi=OUT["bull"], mid=OUT["base_corr"],
      fonte="motor do Apendice B [EST-DIAG]"),
 dict(barra="DCF com custo em % da receita de 2025", lo=OUT["pct_wacc_rec"], hi=OUT["pct_wacc_rec"],
      mid=OUT["pct_wacc_rec"], fonte="margem congelada no pico [EST-DIAG]"),
 dict(barra="Orbia e Rotoplas, 6,0x a 7,2x o EBITDA de 2025", lo=6.0*0.818439, hi=7.2*0.818439,
      mid=6.6*0.818439, fonte="LATAM Premissas D39:D40, fonte nao oficial"),
 dict(barra="M&A na manufatura, 5,9x a 6,6x", lo=5.9*0.818439, hi=6.6*0.818439, mid=6.25*0.818439,
      fonte="GF Data via Mercer 2025, LATAM Premissas D44:D45"),
 dict(barra="Advent 2022, 5,3x o EBITDA de 2025", lo=5.3*0.818439, hi=5.3*0.818439, mid=5.3*0.818439,
      fonte="Brazil Journal [OBS-GRUPO]"),
 dict(barra="Imprensa: alvo de IPO acima de R$ 7 bi", lo=7.0, hi=7.85, mid=7.4,
      fonte="faixa de mercado, sem confirmacao oficial"),
]

with open("cenarios.json", "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)

print("EBITDA com tese:", {a: round(tese["anos"][a]["ebitda"]/1000, 0) for a in ANOS})
print("ND tese:", {k: round(v/1000, 0) for k, v in nd_tese.items()})
print("incremento Brasil:", [round(x/1000, 1) for x in inc_brasil])
print("eq_in 4,34:", round(OUT["retornos"][1]["eq_in"], 2))
for k, v in OUT["retornos"][1]["cels"].items():
    if k.startswith("2030"):
        print("  ", k, "MOIC %.2f TIR %.1f%%" % (v["moic"], 100*v["tir"]))
print("sem tese 2030 5,3x:", {k: round(v["moic"], 2) for k, v in OUT["retornos_sem_tese"][0]["cels"].items() if k == "2030_5.3"})
print("EV com tese %.2f | sem tese %.2f | valor da tese %.2f" % (OUT["ev_com_tese"], OUT["ev_sem_tese"], OUT["ev_com_tese"]-OUT["ev_sem_tese"]))
