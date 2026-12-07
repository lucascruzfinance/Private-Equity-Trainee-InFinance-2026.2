# -*- coding: utf-8 -*-
"""Bateria de cenarios sobre o motor validado. Saida: cenarios.json"""
import json, copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *

BI = 1e6  # R$ mil -> R$ bi

def ev(**kw):
    return rodar(**kw)["ev"]/BI

def wacc_de(rf=0.0540, premio_mult=0.30, premio_add=0.0, kd=0.1565, dv=0.4317,
            erp=0.0747, crp=0.0324, deval=0.0127, cds=0.0221, tax=0.34):
    bu = (0.8590/(1+0.79*(5100000./9300000.)) + 0.9960)/2.
    de = dv/(1-dv)
    beta = bu*(1+(1-tax)*de)
    ke = (rf + beta*(erp-crp) + deval + cds)*(1+premio_mult) + premio_add
    return ke*(1-dv) + kd*(1-tax)*dv, ke, beta

OUT = {}

# ---------- 1. base e verificacao ----------
base = rodar("ipca")
OUT["validacao"] = dict(ev_motor=base["ev"], ev_arquivo=2520094.5,
                        vp_motor=base["vp_fcff"], vp_arquivo=1345631.0,
                        tv_motor=base["vp_tv"], tv_arquivo=1174463.5)
OUT["base_anos"] = {a: {k: base["anos"][a][k] for k in
                    ("receita","mb","ebitda","mebitda","fcff","ll","caixa","divida","ebit","da","capex","dwc","wc")}
                    for a in ANOS}

# ---------- 2. modos de custo ----------
br_prop = receita_brasil(REAL_PROP)
br_arq  = receita_brasil(REAL_ARQ)
br_prop_sane = receita_brasil(REAL_PROP, sane_ipca=True)
br_arq_sane  = receita_brasil(REAL_ARQ,  sane_ipca=True)

OUT["custo"] = {
  "ipca":          ev(modo="ipca"),
  "pct2025":       ev(modo="pct"),
  "media2125":     ev(modo="media"),
  "resina":        ev(modo="resina"),
  "resina_parada": ev(modo="resina", resina_parada=True),
  "resina_grupo":  ev(modo="resina", pvc=PVC_GRUPO),
  "resina_sem_diluicao": ev(modo="resina", resina_parada=True, exp_cogs=1., exp_sga=1.),
  "resina_mp479":  ev(modo="resina", mp_forcado=0.479),
}

# ---------- 3. drivers: os tres contextos ----------
OUT["drivers"] = {
  "ipca":   {"arq": ev(modo="ipca"),   "prop": ev(modo="ipca",   receita_br=br_prop)},
  "pct":    {"arq": ev(modo="pct"),    "prop": ev(modo="pct",    receita_br=br_prop)},
  "resina": {"arq": ev(modo="resina"), "prop": ev(modo="resina", receita_br=br_prop)},
}
OUT["saneamento_ipca"] = {
  "ipca":   ev(modo="ipca",   receita_br=br_arq_sane)  - ev(modo="ipca"),
  "pct":    ev(modo="pct",    receita_br=br_arq_sane)  - ev(modo="pct"),
  "resina": ev(modo="resina", receita_br=br_arq_sane)  - ev(modo="resina"),
}

# ---------- 4. trajetoria de margem (arquitetura de resina) ----------
res = rodar("resina", receita_br=br_prop)
OUT["resina_anos"] = {a: {k: res["anos"][a][k] for k in
                      ("receita","mb","ebitda","mebitda","fcff","ll","vol","cogs","sga","ebit","da","capex","dwc")}
                      for a in ANOS}
OUT["resina_mp"] = {a: mp_pct(a, PVC_DIAG, 0.63)[0] for a in ANOS}
OUT["resina_mp_grupo"] = {a: mp_pct(a, PVC_GRUPO, 0.63)[0] for a in ANOS}
grp = rodar("resina", receita_br=br_prop, pvc=PVC_GRUPO)
OUT["grupo_anos"] = {a: {"mb": grp["anos"][a]["mb"], "ebitda": grp["anos"][a]["ebitda"]} for a in ANOS}
OUT["ev_resina_grupo_drivers"] = grp["ev"]/BI

ipc = rodar("ipca")
OUT["margem_comparada"] = {a: {"arquivo": ipc["anos"][a]["mb"], "resina": res["anos"][a]["mb"],
                               "grupo": grp["anos"][a]["mb"]} for a in ANOS}

# ---------- 5. cascata do EV ----------
casc = []
e0 = ev(modo="ipca"); casc.append(("Modelo de hoje", e0, WACC_ARQ))
e1 = ev(modo="resina"); casc.append(("Margens: arquitetura de resina", e1, WACC_ARQ))
e2 = ev(modo="resina", receita_br=br_prop); casc.append(("Drivers regionais com fonte", e2, WACC_ARQ))
w3,_,_ = wacc_de(premio_mult=0., premio_add=0.02)
e3 = ev(modo="resina", receita_br=br_prop, wacc=w3); casc.append(("Premio aditivo de 2 p.p.", e3, w3))
w4,_,_ = wacc_de(premio_mult=0., premio_add=0.02, kd=0.1205)
e4 = ev(modo="resina", receita_br=br_prop, wacc=w4); casc.append(("Kd na curva (12,05%)", e4, w4))
w5,_,_ = wacc_de(rf=0.0418, premio_mult=0., premio_add=0.02, kd=0.1205)
e5 = ev(modo="resina", receita_br=br_prop, wacc=w5); casc.append(("Rf spot (4,18%)", e5, w5))
w6,ke6,b6 = wacc_de(rf=0.0418, premio_mult=0., premio_add=0.02, kd=0.1205, dv=0.30)
e6 = ev(modo="resina", receita_br=br_prop, wacc=w6); casc.append(("D/V alvo de 30%", e6, w6))
e7 = rodar("resina", receita_br=br_prop, wacc=w6, convencao="corrigida")["ev"]/BI
casc.append(("Data-base 31/12/2025, meio de ano", e7, w6))
OUT["cascata"] = [{"passo": p, "ev": v, "wacc": w} for p, v, w in casc]
OUT["wacc_recomendado"] = dict(wacc=w6, ke=ke6, beta=b6)

# cascata do grupo sobre o custo em % da receita
c2 = []
x0 = ev(modo="pct");                              c2.append(("Custo em % da receita de 2025", x0))
x1 = ev(modo="pct", receita_br=br_prop);          c2.append(("Drivers", x1))
wz,_,_ = wacc_de(premio_mult=0.)
x2 = ev(modo="pct", receita_br=br_prop, wacc=wz); c2.append(("Premio zero", x2))
wy,_,_ = wacc_de(premio_mult=0., kd=0.1205)
x3 = ev(modo="pct", receita_br=br_prop, wacc=wy); c2.append(("Kd 12,05%", x3))
OUT["cascata_mesa"] = [{"passo": p, "ev": v} for p, v in c2]

# ---------- 6. WACC: tabela de combinacoes ----------
combos = [("Arquivo (Rf 5,40%, premio x1,3, Kd 15,65%, D/V contabil)", dict()),
          ("Kd 12,05% mantendo o premio x1,3", dict(kd=0.1205)),
          ("Kd 12,05% com premio de +2 p.p.", dict(kd=0.1205, premio_mult=0., premio_add=0.02)),
          ("Kd 12,05% sem premio", dict(kd=0.1205, premio_mult=0.)),
          ("Rf 4,18% + 2 p.p. + Kd 12,05% + D/V contabil", dict(rf=0.0418, kd=0.1205, premio_mult=0., premio_add=0.02)),
          ("RECOMENDADO: Rf 4,18% + 2 p.p. + Kd 12,05% + D/V 30%", dict(rf=0.0418, kd=0.1205, premio_mult=0., premio_add=0.02, dv=0.30)),
          ("Recomendado sem premio", dict(rf=0.0418, kd=0.1205, premio_mult=0., dv=0.30)),
          ("Recomendado com +4 p.p.", dict(rf=0.0418, kd=0.1205, premio_mult=0., premio_add=0.04, dv=0.30))]
OUT["wacc_combos"] = []
for nome, kw in combos:
    w, ke, b = wacc_de(**kw)
    OUT["wacc_combos"].append(dict(nome=nome, wacc=w, ke=ke, beta=b,
                                   ev=ev(modo="resina", receita_br=br_prop, wacc=w)))

# premio x Kd sobre o custo em % da receita
OUT["premio_kd"] = []
for lab, pm, pa in [("x1,3 (hoje)", .30, 0.), ("zero", 0., 0.), ("+2 p.p.", 0., .02), ("+4 p.p.", 0., .04)]:
    linha = {"premio": lab}
    for kdlab, kdv in [("kd1565", .1565), ("kd1205", .1205)]:
        w, ke, _ = wacc_de(premio_mult=pm, premio_add=pa, kd=kdv)
        linha[kdlab] = dict(wacc=w, ke=ke, ev=ev(modo="pct", receita_br=br_prop, wacc=w))
    OUT["premio_kd"].append(linha)

# ---------- 7. heatmap PVC x cambio ----------
def cambio_desl(d):
    return {a: (CAMBIO[a]*(1+d) if a >= 2026 else CAMBIO[a]) for a in CAMBIO}

OUT["heat"] = []
for pvc_nivel in (600., 680., 756., 860., 963.):
    linha = []
    for d in (-0.15, -0.075, 0., 0.075, 0.15):
        p = dict(PVC_DIAG);
        for a in range(2028, 2036): p[a] = pvc_nivel
        rr = rodar("resina", receita_br=br_prop, pvc=p, cambio=cambio_desl(d))
        linha.append(dict(mb30=rr["anos"][2030]["mb"], ebitda30=rr["anos"][2030]["ebitda"],
                          ev=rr["ev"]/BI))
    OUT["heat"].append({"pvc": pvc_nivel, "cels": linha})

# repasse de 90%
OUT["heat90_centro"] = ev(modo="resina", receita_br=br_prop, repasse=0.90)
p963 = dict(PVC_DIAG)
for a in range(2028, 2036): p963[a] = 963.
OUT["heat90_pior"] = rodar("resina", receita_br=br_prop, pvc=p963,
                           cambio=cambio_desl(0.15), repasse=0.90)["ev"]/BI

# linhas de quebra
def mb30(pvc_nivel, d=0.):
    p = dict(PVC_DIAG)
    for a in range(2028, 2036): p[a] = pvc_nivel
    return rodar("resina", receita_br=br_prop, pvc=p, cambio=cambio_desl(d))["anos"][2030]["mb"]
def ev_de(pvc_nivel, d=0.):
    p = dict(PVC_DIAG)
    for a in range(2028, 2036): p[a] = pvc_nivel
    return rodar("resina", receita_br=br_prop, pvc=p, cambio=cambio_desl(d))["ev"]/BI

def bisseca(f, alvo, lo, hi, n=40):
    for _ in range(n):
        m = (lo+hi)/2.
        if (f(lo)-alvo)*(f(m)-alvo) <= 0: hi = m
        else: lo = m
    return (lo+hi)/2.

OUT["quebra"] = dict(
    pvc_mb35  = bisseca(lambda x: mb30(x), 0.35, 600., 1400.),
    pvc_ev252 = bisseca(lambda x: ev_de(x), 2.52, 600., 1400.),
    cambio_mb35 = CAMBIO[2030]*(1+bisseca(lambda d: mb30(756., d), 0.35, -0.3, 0.8)),
    cambio_ev252 = CAMBIO[2030]*(1+bisseca(lambda d: ev_de(756., d), 2.52, -0.3, 0.8)))

# ---------- 8. WACC x g na arquitetura recomendada ----------
OUT["wacc_g"] = []
for w in (w6-0.02, w6-0.01, w6, w6+0.01, w6+0.02):
    linha = []
    for gg in (0.036, 0.041, 0.046, 0.051, 0.056):
        linha.append(rodar("resina", receita_br=br_prop, wacc=w, g=gg, convencao="corrigida")["ev"]/BI)
    OUT["wacc_g"].append({"wacc": w, "evs": linha})

# ---------- 9. bear / base / bull ----------
pb = dict(PVC_DIAG)
for a in range(2027, 2036): pb[a] = 860.
wbear,_,_ = wacc_de(rf=0.0418, premio_mult=0., premio_add=0.02, kd=0.1205, dv=0.30)
OUT["bear"] = rodar("resina", receita_br=br_arq, pvc=pb, cambio=cambio_desl(0.075),
                    wacc=wbear+0.01, g=0.041, repasse=0.90, convencao="corrigida")["ev"]/BI
OUT["base_corr"] = e7
pbull = dict(PVC_DIAG)
for a in range(2027, 2036): pbull[a] = 680.
wbull,_,_ = wacc_de(rf=0.0418, premio_mult=0., kd=0.1205, dv=0.30)
OUT["bull"] = rodar("resina", receita_br=br_prop, pvc=pbull, wacc=wbull, repasse=0.90,
                    convencao="corrigida")["ev"]/BI
OUT["pct_wacc_rec"] = rodar("pct", receita_br=br_prop, wacc=w6, convencao="corrigida")["ev"]/BI

# ---------- 10. volume real e diluicao ----------
OUT["volume_real"] = {a: res["anos"][a]["vol"] for a in ANOS}
OUT["volume_real_ex"] = {a: rodar("resina")["anos"][a]["vol"] for a in ANOS}

# ---------- 11. breakeven do corte de preco ----------
mc_real = 1 - 0.435 - 475900./4928547.
OUT["breakeven"] = dict(mc=mc_real, c=0.06,
                        dv_be=0.06/(mc_real-0.06), dv_india=0.222,
                        fator_be=(0.06/(mc_real-0.06))/0.222)
OUT["be_tabela"] = []
for mc in (0.30, 0.35, mc_real, 0.45, 0.50):
    linha = []
    for c in (0.02, 0.04, 0.06, 0.08, 0.10):
        linha.append(c/(mc-c) if mc > c else None)
    OUT["be_tabela"].append({"mc": mc, "dv": linha})

# ---------- 12. retornos do fundo ----------
extra = [0., 60000., 120000., 180000., 200000., 205000., 210000., 215000., 220000., 225000.]
tese = rodar("resina", receita_br=br_prop, wacc=w6, convencao="corrigida", ebitda_extra=extra)
OUT["tese_anos"] = {a: dict(ebitda=tese["anos"][a]["ebitda"], ll=tese["anos"][a]["ll"],
                            caixa=tese["anos"][a]["caixa"], divida=tese["anos"][a]["divida"])
                    for a in ANOS}
dl = {a: tese["anos"][a]["divida"] - tese["anos"][a]["caixa"] - APLIC for a in ANOS}
OUT["divida_liquida"] = dl
OUT["retornos"] = []
for entrada in (4.00, 4.34, 5.00):
    linha = {"entrada": entrada, "cels": {}}
    for saida_ano in (2029, 2030, 2031):
        for mult in (4.5, 5.3, 6.0):
            evs = mult*tese["anos"][saida_ano]["ebitda"]/BI
            eq = evs - dl[saida_ano]/BI
            moic = eq/entrada
            tir = moic**(1./(saida_ano-2026)) - 1
            linha["cels"]["%d_%.1f" % (saida_ano, mult)] = dict(moic=moic, tir=tir, eq=eq)
    OUT["retornos"].append(linha)
sem = rodar("resina", receita_br=br_arq, wacc=w6, convencao="corrigida")
dls = {a: sem["anos"][a]["divida"] - sem["anos"][a]["caixa"] - APLIC for a in ANOS}
eq_sem = 5.3*sem["anos"][2030]["ebitda"]/BI - dls[2030]/BI
OUT["sem_tese"] = dict(moic=eq_sem/4.34, tir=(eq_sem/4.34)**0.25-1, ebitda30=sem["anos"][2030]["ebitda"])

# ---------- 13. ancoras externas ----------
OUT["ancoras"] = dict(ebitda2025=818439., ebitda_ltm=884747., advent_ev=5.28, advent_mult=5.3,
                      advent_x_2025=5.3*818.439/1000.)

with open("cenarios.json", "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("cenarios.json gravado")
print("EV base %.3f | resina %.3f | resina+drivers %.3f | corrigido %.3f" %
      (OUT["custo"]["ipca"], OUT["custo"]["resina"], OUT["drivers"]["resina"]["prop"], e7))
print("WACC recomendado %.4f  Ke %.4f  beta %.4f" % (w6, ke6, b6))
print("bear %.2f base %.2f bull %.2f" % (OUT["bear"], e7, OUT["bull"]))
print("quebra:", {k: round(v, 3) for k, v in OUT["quebra"].items()})
print("margem bruta resina:", {a: round(res["anos"][a]["mb"]*100, 1) for a in ANOS})
print("margem EBITDA resina:", {a: round(res["anos"][a]["mebitda"]*100, 1) for a in ANOS})
