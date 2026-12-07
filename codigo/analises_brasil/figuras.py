# -*- coding: utf-8 -*-
"""Gera as 12 figuras do relatorio em PNG 300 dpi."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mp
from matplotlib.ticker import FuncFormatter
import numpy as np
from engine import ANOS, PVC_DIAG, PVC_GRUPO, BRENT, SANEAMENTO, CAMBIO

D = json.load(open("cenarios.json", encoding="utf-8"))
os.makedirs("fig", exist_ok=True)
MAR, CIN, TIJ, PET, VER = "#1F3A5F", "#8A8F98", "#9C3B2E", "#2E6E7E", "#4F7942"
plt.rcParams.update({"font.size": 8.5, "font.family": "DejaVu Sans", "axes.edgecolor": CIN,
                     "axes.linewidth": .7, "axes.labelcolor": "#333333", "text.color": "#222222",
                     "xtick.color": "#555555", "ytick.color": "#555555", "axes.grid": True,
                     "grid.color": "#E3E6EA", "grid.linewidth": .6, "figure.dpi": 300})
pv = lambda v: ("%.1f" % v).replace(".", ",")
pct = lambda v: ("%.1f%%" % (100*v)).replace(".", ",")

def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig("fig/%s.png" % nome, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("fig/%s.png" % nome)

def limpa(ax, top=True, right=True):
    for s, on in (("top", top), ("right", right)):
        ax.spines[s].set_visible(not on)

# ---- 1. mapa de fluxo das abas ----
fig, ax = plt.subplots(figsize=(7.1, 4.3))
ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 6.6)
caixas = [
 (0.2, 5.4, 2.0, .75, "Macro\nIPCA, cambio, CDI,\nBrent, Treasury", CIN),
 (0.2, 4.3, 2.0, .75, "Investimento\nDrivers", CIN),
 (0.2, 3.2, 2.0, .75, "Ganho Share\nBrasil", TIJ),
 (0.2, 2.1, 2.0, .75, "Build Up EUA\nBuild Up LATAM", CIN),
 (0.2, 1.0, 2.0, .75, "Build Up EUA\nInFinance  (orfa)", TIJ),
 (2.9, 4.8, 2.1, .9, "Build Up Brasil\nEx-InFinance", MAR),
 (2.9, 3.0, 2.1, .9, "Build Up Brasil\nInFinance", MAR),
 (5.6, 4.8, 1.9, .9, "Modelo\nEx-InFinance", MAR),
 (5.6, 3.0, 1.9, .9, "Modelo\nInFinance", MAR),
 (8.0, 4.8, 1.8, .9, "DCF Ex\nEV 2,52 bi", PET),
 (8.0, 3.0, 1.8, .9, "DCF In\nEV 3,45 bi", PET),
 (5.6, 1.4, 1.9, .75, "WACC\n14,76%", TIJ),
 (8.0, 1.4, 1.8, .75, "FCFF / Multiplos\nquebradas", TIJ),
]
for x, y, w, h, t, c in caixas:
    ax.add_patch(mp.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05",
                 fc="white", ec=c, lw=1.3))
    ax.text(x+w/2, y+h/2, t, ha="center", va="center", fontsize=7, color=c)
setas = [(2.2,5.77,.65,0),(2.2,4.67,.65,.35),(2.2,4.67,.65,-1.0),(2.3,3.57,.55,-.1),
         (2.2,2.47,3.35,2.4),(2.2,2.47,3.35,.6),(5.0,5.25,.55,0),(5.0,3.45,.55,0),
         (7.5,5.25,.45,0),(7.5,3.45,.45,0),(6.55,2.15,0,.8),(7.5,1.77,.45,0)]
for x, y, dx, dy in setas:
    ax.annotate("", xy=(x+dx, y+dy), xytext=(x, y),
                arrowprops=dict(arrowstyle="->", color=CIN, lw=.9))
ax.text(5, 6.3, "Fluxo de dados do modelo  —  vermelho: aba com defeito ou desligada",
        ha="center", fontsize=8, color="#444444")
salvar(fig, "f01_mapa")

# ---- 2. margem bruta e EBITDA ----
hist_a = [2021, 2022, 2023, 2024, 2025]
mb_h = [.3518, .3688, .4088, .3852, .4178]
meb_h = [.1766, .1782, .1314, .1200, .1661]
mb_arq = [D["base_anos"][str(a)]["mb"] for a in ANOS]
meb_arq = [D["base_anos"][str(a)]["mebitda"] for a in ANOS]
mb_res = [D["resina_anos"][str(a)]["mb"] for a in ANOS]
meb_res = [D["resina_anos"][str(a)]["mebitda"] for a in ANOS]
fig, axs = plt.subplots(1, 2, figsize=(7.1, 2.9))
for ax, h, a_, r, tit in ((axs[0], mb_h, mb_arq, mb_res, "Margem bruta [%]"),
                          (axs[1], meb_h, meb_arq, meb_res, "Margem EBITDA [%]")):
    ax.plot(hist_a, [100*x for x in h], color=MAR, lw=2, marker="o", ms=3, label="Realizado")
    ax.plot([2025]+ANOS, [100*h[-1]]+[100*x for x in a_], color=TIJ, lw=1.6, ls="--", label="Modelo de hoje")
    ax.plot([2025]+ANOS, [100*h[-1]]+[100*x for x in r], color=PET, lw=1.8, label="Arquitetura de resina")
    ax.set_title(tit, fontsize=8.5, color="#333333", loc="left")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: pv(v)))
    ax.axvspan(2025.5, 2035.5, color="#F2F4F7", zorder=0)
    limpa(ax)
axs[0].legend(frameon=False, fontsize=7, loc="lower left")
salvar(fig, "f02_margens")

# ---- 3. cadeia da resina ----
fig, ax = plt.subplots(figsize=(7.1, 2.2))
ax.axis("off"); ax.set_xlim(0, 10.4); ax.set_ylim(0, 2.3)
elos = ["Petroleo e nafta\n(carvao na China)", "Eteno", "PVC resina\nparidade de importacao",
        "Materia-prima\n43,5% da receita\n~75% do CPV", "Repasse de ~63%\nao preco, com um\ntrimestre de defasagem",
        "Margem bruta"]
for i, t in enumerate(elos):
    x = .12 + i*1.72
    c = MAR if i < 3 else PET
    ax.add_patch(mp.FancyBboxPatch((x, .55), 1.5, 1.1, boxstyle="round,pad=0.05",
                 fc="white", ec=c, lw=1.3))
    ax.text(x+.75, 1.1, t, ha="center", va="center", fontsize=6.6, color=c)
    if i < 5:
        ax.annotate("", xy=(x+1.68, 1.1), xytext=(x+1.52, 1.1),
                    arrowprops=dict(arrowstyle="->", color=CIN, lw=1))
ax.text(5.2, .22, "A margem sobe quando a resina cai e cede quando a resina sobe, "
        "nunca na proporcao cheia, porque a marca segura preco",
        ha="center", fontsize=7, color="#555555", style="italic")
ax.text(5.2, 2.05, "Cadeia economica do custo da Tigre", ha="center", fontsize=8.5, color="#333333")
salvar(fig, "f03_cadeia")

# ---- 4. PVC: grupo x diagnostico ----
fig, ax = plt.subplots(figsize=(7.1, 2.8))
ax.plot(ANOS, [PVC_DIAG[a] for a in ANOS], color=PET, lw=2, marker="o", ms=3.5,
        label="Diagnostico: 887 - 850 - 790 - 756")
ax.plot(ANOS, [PVC_GRUPO[a] for a in ANOS], color=TIJ, lw=1.6, ls="--", marker="s", ms=3.5,
        label="Trajetoria do grupo, com miniciclo em 2030-32")
ax.axhline(756, color=CIN, lw=.9, ls=":")
ax.text(2029.0, 700, "756 = media de 2024, 2025 e 1S26", fontsize=6.5, color=CIN, ha="left")
ax.set_ylabel("PVC Asia [US$/t]"); ax.set_ylim(690, 960)
ax2 = ax.twinx(); ax2.grid(False)
ax2.plot(ANOS, [BRENT[a] for a in ANOS], color=CIN, lw=1.2, ls="-.", label="Brent da aba Macro")
ax2.set_ylabel("Brent [US$/bbl]", color=CIN)
ax.legend(frameon=False, fontsize=7, loc="upper center")
ax2.legend(frameon=False, fontsize=7, loc="lower right")
ax.set_title("O miniciclo de 2030-32 do grupo contraria o Brent da propria aba Macro, que so cai",
             fontsize=8, color="#333333", loc="left")
limpa(ax, right=False)
salvar(fig, "f04_pvc")

# ---- 5. heatmap PVC x cambio ----
M = np.array([[c["ev"] for c in l["cels"]] for l in D["heat"]])
MB = np.array([[c["mb30"] for c in l["cels"]] for l in D["heat"]])
fig, ax = plt.subplots(figsize=(7.1, 3.4))
im = ax.imshow(M, cmap="RdYlGn", aspect="auto", vmin=-1, vmax=7.5)
ax.set_xticks(range(5)); ax.set_xticklabels(["-15%", "-7,5%", "base\n5,41", "+7,5%", "+15%"])
ax.set_yticks(range(5)); ax.set_yticklabels(["%d" % l["pvc"] for l in D["heat"]])
ax.set_xlabel("Cambio de 2030 deslocado contra a aba Macro")
ax.set_ylabel("PVC Asia de 2028 em diante [US$/t]")
for i in range(5):
    for j in range(5):
        ax.text(j, i, "EV %s\nMB %s" % (pv(M[i, j]), pct(MB[i, j])), ha="center", va="center",
                fontsize=6.6, color="#1a1a1a")
ax.add_patch(mp.Rectangle((1.5, 1.5), 1, 1, fill=False, ec=MAR, lw=2))
ax.grid(False)
q = D["quebra"]
ax.set_title("Enterprise value [R$ bi] e margem bruta de 2030   |   quebra: MB < 35%% com PVC >= %d; "
             "EV volta a 2,52 com PVC >= %d" % (round(q["pvc_mb35"]), round(q["pvc_ev252"])),
             fontsize=7.4, color="#333333", loc="left")
salvar(fig, "f05_heat")

# ---- 6. breakeven do corte de preco ----
fig, ax = plt.subplots(figsize=(7.1, 3.0))
cs = np.linspace(.01, .12, 60)
for mc, cor, lab in ((.278, TIJ, "27,8%  (divisao do proprio arquivo, C41 = 59% fixo)"),
                     (.408, CIN, "40,8%  (estimativa intermediaria)"),
                     (.4684, PET, "46,8%  (so materia-prima e despesas variaveis de venda)")):
    ax.plot(100*cs, [100*c/(mc-c) if mc > c else np.nan for c in cs], color=cor, lw=1.8,
            label="Margem de contribuicao de " + lab)
ax.axhline(22.2, color=MAR, lw=1.3, ls="--")
ax.text(1.2, 23.4, "22,2% = ganho de volume implicito pelo caso India com fator 1", fontsize=6.8, color=MAR)
ax.axvline(6, color="#555555", lw=.9, ls=":")
ax.text(6.15, 44, "corte proposto\nde 6%", fontsize=6.8, color="#555555")
ax.set_xlabel("Corte de preco [%]"); ax.set_ylabel("Ganho de volume necessario [%]")
ax.set_ylim(0, 50); ax.legend(frameon=False, fontsize=6.4, loc="upper left", bbox_to_anchor=(0, .88))
ax.set_title("Curva de breakeven do corte de preco: abaixo da curva, o desconto destroi valor",
             fontsize=8, color="#333333", loc="left")
limpa(ax)
salvar(fig, "f06_breakeven")

# ---- 7. trajetoria de share ----
sh_s = [.1419, .1419, .1734, .1671, .1621, .1580, .1548, .1522, .1502, .1485, .1472]
sh_i = [.1967, .1967, .2404, .2317, .2247, .2191, .2146, .2111, .2082, .2059, .2041]
anos2 = [2025]+ANOS
fig, ax = plt.subplots(figsize=(7.1, 2.9))
ax.plot(anos2, [100*x for x in sh_i], color=MAR, lw=2, marker="o", ms=3, label="Incorporadoras")
ax.plot(anos2, [100*x for x in sh_s], color=PET, lw=2, marker="s", ms=3, label="Saneamento")
ax.axhline(19.67, color=MAR, lw=.8, ls=":"); ax.axhline(14.19, color=PET, lw=.8, ls=":")
ax.axvspan(2026.5, 2027.5, color="#FBEAE7", zorder=0)
ax.text(2027, 25.6, "unico ano em que\no corte e cobrado", ha="center", fontsize=6.8, color=TIJ)
ax.set_ylabel("Share da Tigre [%]")
ax.legend(frameon=False, fontsize=7.5)
ax.set_title("O share sobe em 2027 e decai a 20% ao ano, mas o preco volta ao cheio ja em 2027",
             fontsize=8, color="#333333", loc="left")
limpa(ax)
salvar(fig, "f07_share")

# ---- 8. waterfall da cascata ----
casc = D["cascata"]
fig, ax = plt.subplots(figsize=(7.1, 3.4))
prev = casc[0]["ev"]
ax.bar(0, prev, color=CIN, width=.6)
ax.text(0, prev+.08, pv(prev), ha="center", fontsize=7)
for i, c in enumerate(casc[1:], start=1):
    d = c["ev"]-prev
    ax.bar(i, abs(d), bottom=min(prev, c["ev"]), color=(VER if d > 0 else TIJ), width=.6)
    ax.text(i, max(prev, c["ev"])+.08, ("+" if d > 0 else "") + pv(d), ha="center", fontsize=6.8,
            color=(VER if d > 0 else TIJ))
    prev = c["ev"]
ax.bar(len(casc), prev, color=MAR, width=.6)
ax.text(len(casc), prev+.08, pv(prev), ha="center", fontsize=7, color=MAR)
ax.axhline(4.34, color=MAR, lw=1, ls="--")
ax.text(.1, 4.42, "regua Advent: 5,3x o EBITDA de 2025 = R$ 4,34 bi", fontsize=6.8, color=MAR)
rot = ["Hoje", "Margens", "Drivers", "Premio\n+2 p.p.", "Kd na\ncurva", "Rf spot",
       "D/V 30%", "Data-base\nmeio de ano", "Corrigido"]
ax.set_xticks(range(len(rot))); ax.set_xticklabels(rot, fontsize=6.8)
ax.set_ylabel("Enterprise value [R$ bi]")
ax.set_title("Das correcoes, so a terceira e premissa de crescimento; as demais sao custo e custo de capital",
             fontsize=8, color="#333333", loc="left")
limpa(ax)
salvar(fig, "f08_cascata")

# ---- 9. football field ----
fb = D["football"]
fig, ax = plt.subplots(figsize=(7.1, 3.1))
for i, b in enumerate(fb):
    y = len(fb)-1-i
    lo, hi = b["lo"], b["hi"]
    if hi-lo < .05: lo, hi = lo-.03, hi+.03
    ax.barh(y, hi-lo, left=lo, height=.5, color=(MAR if i == 0 else CIN), alpha=.85)
    ax.text(hi+.12, y, pv(b["lo"]) + (" a " + pv(b["hi"]) if b["hi"]-b["lo"] > .05 else ""),
            va="center", fontsize=6.8)
ax.set_yticks(range(len(fb)))
ax.set_yticklabels([b["barra"] for b in reversed(fb)], fontsize=6.8)
ax.axvline(D["base_corr"], color=PET, lw=1.4, ls="--")
ax.text(D["base_corr"]+.06, -.75, "DCF corrigido\n%s" % pv(D["base_corr"]), fontsize=6.6, color=PET)
ax.axvline(4.34, color=MAR, lw=1.1, ls=":")
ax.set_xlabel("Enterprise value [R$ bi]"); ax.set_xlim(0, 9.2)
ax.grid(axis="y", visible=False)
ax.set_title("Football field do enterprise value", fontsize=8.5, color="#333333", loc="left")
limpa(ax)
salvar(fig, "f09_football")

# ---- 10. retornos e atribuicao ----
fig, axs = plt.subplots(1, 2, figsize=(7.1, 3.0), gridspec_kw={"width_ratios": [1.15, 1]})
ax = axs[0]
r434 = [l for l in D["retornos"] if abs(l["entrada"]-4.34) < .01][0]["cels"]
anos_s, mults = [2029, 2030, 2031], [4.5, 5.3, 6.0]
Z = np.array([[r434["%d_%.1f" % (a, m)]["tir"] for a in anos_s] for m in mults])
im = ax.imshow(100*Z, cmap="RdYlGn", aspect="auto", vmin=0, vmax=22)
ax.set_xticks(range(3)); ax.set_xticklabels(anos_s)
ax.set_yticks(range(3)); ax.set_yticklabels(["%s x" % pv(m) for m in mults])
for i in range(3):
    for j in range(3):
        c = r434["%d_%.1f" % (anos_s[j], mults[i])]
        ax.text(j, i, "%sx\n%s" % (("%.2f" % c["moic"]).replace(".", ","), pct(c["tir"])),
                ha="center", va="center", fontsize=7)
ax.set_xlabel("Ano de saida"); ax.set_ylabel("Multiplo de saida")
ax.set_title("MOIC e TIR, entrada a R$ 4,34 bi", fontsize=7.6, color="#333333", loc="left")
ax.grid(False)
ax = axs[1]
at = D["atribuicao"]
itens = [("Crescimento\nde EBITDA", at["ebitda"], MAR), ("  dos quais\nciclo da resina", at["ciclo"], CIN),
         ("  dos quais\ntese", at["tese"], PET), ("Multiplo", at["multiplo"], CIN),
         ("Desalavancagem\ne caixa", at["desalavancagem"], VER)]
ax.bar(range(len(itens)), [v for _, v, _ in itens], color=[c for _, _, c in itens], width=.62)
for i, (_, v, _) in enumerate(itens):
    ax.text(i, v+.04, pv(v), ha="center", fontsize=6.8)
ax.set_xticks(range(len(itens)))
ax.set_xticklabels([n for n, _, _ in itens], fontsize=6.2)
ax.set_ylabel("R$ bi de equity")
ax.set_title("Atribuicao do ganho de equity", fontsize=7.6, color="#333333", loc="left")
limpa(ax)
salvar(fig, "f10_retornos")

# ---- 11. WACC em construcao ----
fig, ax = plt.subplots(figsize=(7.1, 2.9))
combos = D["wacc_combos"]
nomes = ["Arquivo", "Kd 12,05%", "Kd + 2 p.p.", "Kd sem premio", "Rf spot,\nD/V contabil",
         "RECOMENDADO", "Sem premio", "Com +4 p.p."]
ax.bar(range(len(combos)), [100*c["wacc"] for c in combos],
       color=[MAR if "RECOMEND" in c["nome"] else CIN for c in combos], width=.6)
for i, c in enumerate(combos):
    ax.text(i, 100*c["wacc"]+.12, pct(c["wacc"]), ha="center", fontsize=6.6)
ax.set_xticks(range(len(combos))); ax.set_xticklabels(nomes, fontsize=6.2)
ax.set_ylabel("WACC [%]"); ax.set_ylim(0, 17)
ax.set_title("WACC por combinacao de escolhas", fontsize=8, color="#333333", loc="left")
limpa(ax)
salvar(fig, "f11_wacc")

# ---- 12. saneamento nominal x real ----
fig, axs = plt.subplots(1, 2, figsize=(7.1, 2.9))
ax = axs[0]
for rg, cor, lab in (("NE", PET, "Nordeste"), ("CO", VER, "Centro-Oeste"), ("N", CIN, "Norte"),
                     ("SE", MAR, "Sudeste"), ("S", TIJ, "Sul")):
    s = SANEAMENTO[rg]
    ax.plot(ANOS, [100*v/s[0] for v in s], color=cor, lw=1.6, label=lab)
ax.set_ylabel("2026 = 100"); ax.legend(frameon=False, fontsize=6.6, ncol=2)
ax.set_title("Investimento em saneamento, como esta no arquivo", fontsize=7.4, color="#333333", loc="left")
limpa(ax)
ax = axs[1]
cres = {rg: [SANEAMENTO[rg][i+1]/SANEAMENTO[rg][i]-1 for i in range(7)] for rg in SANEAMENTO}
ipca = [.046, .040, .038, .038, .038, .038, .038]
for rg, cor, lab in (("NE", PET, "Nordeste"), ("CO", VER, "Centro-Oeste"), ("N", CIN, "Norte")):
    ax.plot(range(2027, 2034), [100*v for v in cres[rg]], color=cor, lw=1.6, marker="o", ms=3, label=lab)
ax.plot(range(2027, 2034), [100*v for v in ipca], color="#222222", lw=1.3, ls="--", label="IPCA da aba Macro")
ax.plot(range(2027, 2034), [100*((1+ipca[i])*(1.025 if i < 2 else 1.02)-1) for i in range(7)],
        color=TIJ, lw=1.3, ls=":", label="IPCA x 2,5% a 2,0% real")
ax.set_ylabel("Crescimento anual [%]"); ax.legend(frameon=False, fontsize=6.4)
ax.set_title("NE, CO e N ja crescem IPCA mais real: as linhas sao nominais",
             fontsize=7.4, color="#333333", loc="left")
limpa(ax)
salvar(fig, "f12_saneamento")
print("todas as figuras geradas")
