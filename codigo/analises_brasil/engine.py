# -*- coding: utf-8 -*-
"""Motor que replica o DCF Ex-InFinance do arquivo do grupo (EV 2.520.094,5 R$ mil).
Modos de COGS/SG&A: ipca (arquivo), pct (% da receita de 2025), resina (proposta)."""

ANOS = list(range(2026, 2036))
IPCA   = {2026:.051,2027:.046,2028:.040,2029:.038,2030:.038,2031:.038,2032:.038,2033:.038,2034:.038,2035:.038}
CDI    = {2026:.14,2027:.12,2028:.11,2029:.11,2030:.11,2031:.11,2032:.11,2033:.11,2034:.11,2035:.11}
CAMBIO = {2025:5.5879,2026:5.18,2027:5.23,2028:5.31,2029:5.36,2030:5.41,2031:5.47,2032:5.52,2033:5.58,2034:5.58,2035:5.58}
BRENT  = {2025:69.,2026:95.99,2027:96.18,2028:82.06,2029:76.61,2030:73.04,2031:70.15,2032:67.61,2033:65.51,2034:64.,2035:62.88}

# histórico consolidado (Modelo Ex-InFinance, coluna H = 2025)
H = dict(receita=4928547., cogs=-2869543., sga=-1430354., ebit=628650., da=189789., ebitda=818439.,
         ppe=1188012., wc=989630., caixa=305224., aplic=237456., divida=1476180., pl=1943429.)
VC_HIST = [-18777., -49250., -76355., -61885., -134760.]   # variações cambiais 2021-2025
DERIV   = 847.4             # AVERAGE(D38:H38)
ELIM_PCT = -0.0158893715761942
DIAS = dict(cr=63.190100, est=88.923230, forn=63.180730, obr=18.703410)
CAPEX_PCT, DA_PCT = 0.03606370, 0.13254690
KD, TAX, PAYOUT, TJLP, ALVO_DIV = 0.1565, 0.34, 0.92931446, 0.0916, 2.21578330
WACC_ARQ, G_ARQ = 0.1476090, 0.046
APLIC = 237456.

# receita por região, valores do arquivo (R$ mil)
BR_EX = [3144210.6,3405121.6,3526243.0,3672045.7,3843921.3,3988939.6,4177242.5,4382435.7,4574399.3,4776042.3]
BR_IN = [3090016.5,3635641.8,3711108.2,3823656.9,3970481.2,4091400.8,4262859.4,4454434.4,4633853.5,4825170.7]
EUA   = [520014.1,507035.7,497241.7,484860.1,472745.6,461738.5,450118.1,439541.8,424598.8,410163.8]
LATAM = [1234234.9,1302009.9,1382693.2,1458988.5,1537301.6,1622724.4,1709671.9,1804448.6,1884088.3,1967332.9]

# Build Up Brasil: mercado x intensidade x share
SANEAMENTO = {
 "SE":[24272455,31975905,28673397,27269533,26762256,23946330,24414941,25462218,25462218,25462218],
 "S" :[ 4741150, 6245869, 6357201, 6771629, 8026302, 8269679, 8494378, 8870280, 8870280, 8870280],
 "NE":[ 4748866, 5090879, 5431561, 5761799, 6100363, 6458820, 6838340, 7240161, 7240161, 7240161],
 "CO":[ 2424346, 2598947, 2772869, 2941459, 3114299, 3297296, 3491045, 3696178, 3696178, 3696178],
 "N" :[ 1055303, 1131306, 1207013, 1280400, 1355636, 1435293, 1519631, 1608925, 1608925, 1608925]}
PESOS = {"incorp":{"SE":.5331,"S":.1968,"NE":.1825,"CO":.0557,"N":.0316},
         "auto"  :{"SE":.5170,"S":.1691,"NE":.1719,"CO":.0906,"N":.0513},
         "irrig" :{"SE":.4904,"S":.1251,"NE":.2306,"CO":.1256,"N":.0282}}
REAL_ARQ = {"incorp":{"SE":.011,"S":.017,"NE":.025,"CO":.010,"N":.020},
            "auto"  :{"SE":.005,"S":.010,"NE":.020,"CO":.005,"N":.010},
            "irrig" :{"SE":.020,"S":.005,"NE":.030,"CO":.010,"N":.005}}
REAL_PROP= {"incorp":{"SE":.020,"S":.029,"NE":.028,"CO":.035,"N":.041},
            "auto"  :{"SE":.013,"S":.022,"NE":.021,"CO":.028,"N":.034},
            "irrig" :{"SE":.017,"S":.026,"NE":.025,"CO":.032,"N":.038}}
BASE_MERC = {"incorp":292300000.,"auto":238900000.,"irrig":4804655.}
INTENS    = {"incorp":.0083,"auto":.0210,"irrig":.2000,"sane":.0746}
SHARE_EX  = {"incorp":0.19674171,"auto":0.38116089,"irrig":0.20800000,"sane":0.14189684}

def ipca_acum(ano):
    f = 1.
    for a in range(2026, ano+1):
        f *= 1 + IPCA[a]
    return f

def receita_brasil(real=None, sane_ipca=False, shares=None):
    real = real or REAL_ARQ
    sh = shares or {k: [SHARE_EX[k]]*10 for k in SHARE_EX}
    out = []
    for i, ano in enumerate(ANOS):
        acc = ipca_acum(ano)
        tot = 0.
        for drv in ("incorp","auto","irrig"):
            merc = 0.
            for reg, p in PESOS[drv].items():
                merc += BASE_MERC[drv]*p*((1+real[drv][reg])**(i+1))
            tot += merc*acc*INTENS[drv]*sh[drv][i]
        ms = sum(SANEAMENTO[rg][i] for rg in SANEAMENTO)
        if sane_ipca:
            ms *= acc
        tot += ms*INTENS["sane"]*sh["sane"][i]
        out.append(tot)
    return out

# ---------------- arquitetura de resina ----------------
MP_2025_PCT = 0.435
SF_COGS     = 582601.
DA_NO_CPV   = 0.75
SGA_VAR_PCT = 475900./4928547.
SGA_FIXO    = -H["sga"] - 475900.
PVC_DIAG  = {2026:887.,2027:850.,2028:790.,2029:756.,2030:756.,2031:756.,2032:756.,2033:756.,2034:756.,2035:756.}
PVC_GRUPO = {2026:887.,2027:821.,2028:756.,2029:756.,2030:789.,2031:821.,2032:789.,2033:756.,2034:756.,2035:756.}
PVC_2025, PVC_2024 = 685., 773.

def mp_pct(ano, pvc, repasse, defas=True, cambio=None):
    cam = cambio or CAMBIO
    if defas:
        # 2026: 4T25 entra no custo do 1T26; 657 no 2T; 963 no 3T e no 4T
        ef = (PVC_2025 + 657. + 963.*2)/4. if ano == 2026 else .75*pvc[ano] + .25*pvc[ano-1]
        ef25 = .75*PVC_2025 + .25*PVC_2024
    else:
        ef, ef25 = pvc[ano], PVC_2025
    dR = (ef*cam[ano])/(ef25*cam[2025]) - 1
    rep = repasse[ano] if isinstance(repasse, dict) else repasse
    return MP_2025_PCT*(1+dR)/(1+rep*MP_2025_PCT*dR), dR

def rodar(modo="ipca", receita_br=None, eua=None, latam=None, pvc=None, repasse=0.63,
          exp_cogs=0.4, exp_sga=0.5, wacc=WACC_ARQ, g=G_ARQ, convencao="arquivo",
          sga099=True, resina_parada=False, defas=True, ebitda_extra=None, cambio=None,
          mp_forcado=None):
    br = receita_br if receita_br is not None else BR_EX
    eu = eua   if eua   is not None else EUA
    la = latam if latam is not None else LATAM
    pvc = pvc or PVC_DIAG
    cam = cambio or CAMBIO
    r = {}
    cogs_ant, sga_ant = H["cogs"], H["sga"]
    pl_ant, caixa_ant = H["pl"], H["caixa"]
    ppe_ant, wc_ant, div_ant = H["ppe"], H["wc"], H["divida"]
    vc = list(VC_HIST)
    for i, ano in enumerate(ANOS):
        bruta = br[i] + eu[i] + la[i]
        rec = bruta + ELIM_PCT*bruta
        acc = ipca_acum(ano)
        vol = (rec/H["receita"])/acc
        da = ppe_ant*DA_PCT
        if modo == "ipca":
            cogs = cogs_ant*(1+IPCA[ano])
            sga  = sga_ant*(1+IPCA[ano])*(0.99 if (sga099 and ano <= 2027) else 1.)
        elif modo == "pct":
            cogs = rec*(H["cogs"]/H["receita"])
            sga  = rec*(H["sga"]/H["receita"])
        elif modo == "media":
            cogs = rec*(-0.613545)
            sga  = rec*(H["sga"]/H["receita"])
        else:
            if mp_forcado is not None:
                mpp = mp_forcado
            elif resina_parada:
                mpp = MP_2025_PCT
            else:
                mpp, _ = mp_pct(ano, pvc, repasse, defas, cam)
            cogs = -(mpp*rec + SF_COGS*acc*vol**exp_cogs + DA_NO_CPV*da)
            sga  = -(SGA_VAR_PCT*rec + SGA_FIXO*acc*vol**exp_sga)
        cogs_ant, sga_ant = cogs, sga
        lb = rec + cogs
        ebit = lb + sga
        ebitda = ebit + da
        if ebitda_extra:
            ebitda += ebitda_extra[i]; ebit += ebitda_extra[i]
        divida = ALVO_DIV*ebitda
        desp = KD*divida
        rec_fin = CDI[ano]*(caixa_ant + APLIC)
        # I37 = AVERAGE(D37:H37); J37 = I37; K37 em diante = média móvel de 5 anos
        vcam = vc[i+4] if ano == 2027 else sum(vc[-5:])/5.
        vc.append(vcam)
        rf = rec_fin - desp + vcam + DERIV
        ebt = ebit + rf
        jcp = max(0., min(TJLP*pl_ant, .5*ebt*(1-TAX)))
        ir = -(ebt-jcp)*TAX
        ll = ebt + ir
        divd = max(PAYOUT*ll, jcp)
        pl = pl_ant + ll - divd
        cr   =  DIAS["cr"]*rec/365.
        est  = -DIAS["est"]*cogs/365.
        forn = -DIAS["forn"]*cogs/365.
        obr  = -DIAS["obr"]*sga/365.
        wc = cr + est - forn - obr
        dwc = wc - wc_ant
        capex = CAPEX_PCT*rec
        ppe = ppe_ant + capex - da
        caixa = caixa_ant + (ll + da - dwc) - capex - divd + (divida - div_ant)
        fcff = ebit*(1-TAX) + jcp*TAX - capex - dwc + da
        r[ano] = dict(receita=rec, cogs=cogs, lb=lb, mb=lb/rec, sga=sga, ebit=ebit, da=da,
                      ebitda=ebitda, mebitda=ebitda/rec, divida=divida, desp=desp, rf=rf,
                      ebt=ebt, jcp=jcp, ir=ir, ll=ll, divd=divd, pl=pl, wc=wc, dwc=dwc,
                      capex=capex, ppe=ppe, caixa=caixa, fcff=fcff, vol=vol)
        cogs_ant, sga_ant, pl_ant, caixa_ant = cogs, sga, pl, caixa
        ppe_ant, wc_ant, div_ant = ppe, wc, divida
    if convencao == "arquivo":
        fat = {a: (0. if a == 2026 else 1/(1+wacc)**ANOS.index(a)) for a in ANOS}
    else:
        fat = {a: 1/(1+wacc)**(ANOS.index(a)+0.5) for a in ANOS}
    vp = sum(r[a]["fcff"]*fat[a] for a in ANOS)
    tv = r[2035]["fcff"]*(1+g)/(wacc-g)
    vptv = tv*fat[2035]
    return dict(anos=r, vp_fcff=vp, vp_tv=vptv, ev=vp+vptv, tv=tv, fator=fat)

if __name__ == "__main__":
    b = rodar("ipca")
    print("EV modo arquivo .......... {:>14,.1f}   (alvo 2.520.094,5)".format(b["ev"]))
    print("  VP dos FCFF ............ {:>14,.1f}   (alvo 1.345.631,0)".format(b["vp_fcff"]))
    print("  VP do valor terminal ... {:>14,.1f}   (alvo 1.174.463,5)".format(b["vp_tv"]))
    alvo_e = {2026:473937.8,2027:595177.0,2030:670275.0,2035:899541.4}
    alvo_f = {2026:229144.8,2027:221045.8,2030:269839.3,2035:393896.4}
    alvo_l = {2026:124124.2,2027:136763.9,2030:161628.6,2035:269843.5}
    print("\n ano    EBITDA calc /  arquivo       FCFF calc /  arquivo       LL calc /  arquivo")
    for a in (2026,2027,2030,2035):
        x = b["anos"][a]
        print(" {}  {:>11,.1f} /{:>10,.1f}  {:>11,.1f} /{:>10,.1f}  {:>11,.1f} /{:>10,.1f}".format(
            a, x["ebitda"], alvo_e[a], x["fcff"], alvo_f[a], x["ll"], alvo_l[a]))
    bb = receita_brasil()
    print("\n Receita Brasil reconstruida x arquivo (2026, 2030, 2035):")
    for i in (0,4,9):
        print("  {}  {:>12,.1f} / {:>12,.1f}".format(ANOS[i], bb[i], BR_EX[i]))
