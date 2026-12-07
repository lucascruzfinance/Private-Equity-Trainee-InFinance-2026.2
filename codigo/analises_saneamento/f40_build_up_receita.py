# Fase 40: tese de saneamento no Sul e no Sudeste, 2026-2033.
# Simplificacao do autor (17/10/2026): saneamento e UM mercado so. Agua e esgoto, publico e privado, entram somados (o valor total
# investido), com a mesma dinamica (a do saneamento privado): um coeficiente de rede so, sem divisao por comprador. A distancia das
# fabricas (Amanco/Krona mais perto) nao entra.
# Cadeia: investimento por UF -> mercado de tubo de PVC -> share com rampa -> receita -> EBITDA -> lucro -> caixa -> VPL.
# Premissas do autor: margem do incremental = a da E4 (22,8%); prazo so sobre a receita antiga de saneamento (R$ 6,1 mi); rampa de
# 2 anos (27,5% em 2027); proxies gerais aceitas. Confere as somas e grava o JSON que f40_ops_excel_grupo.py usa.
import csv, json, sys
from pathlib import Path

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
CSV = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados/p4_investimento_total_uf_ano.csv"
SAIDA = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
ANOS = list(range(2026, 2034))
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]

# premissas (Excel do grupo, lidas em 17/10/2026)
BASE = dict(rede=(0.60 + 0.58) / 2,          # media de Calculo_Saneamento C55 e C56 (agua e esgoto juntos)
            mat=0.23, pvc=0.55,              # C57, C58
            s0=2946.926 * 0.132 / (27870 * 0.59 * 0.23 * 0.55), alvo=2946.926 / 10700,  # receita saneamento / mercado Brasil 2024; Tigre / setor
            rampa=2, margem=0.22800117123629604, ir=0.243,     # decisao do autor; C82; IR e CSLL de 24,3% (decisao do autor, 17/10/2026)
            # prazo: +9 dias so para o saneamento (decisao do autor, 17/10/2026; PMR 60,9 -> 69,9)
            dpmr=9.0, pmr0=60.937052035823136, giro_mult=1.0,
            rec_antiga=4928.547 * 0.6170879719736111 * 0.132,  # Modelo!G22 x C87 x C62 (R$ mi)
            pme=88.92319961750007, pmp=58.06065112110186, cpv=2869543 / 4928547,
            wacc=0.1555, esc=1.0,
            # reajuste anual do preco do tubo pelo IPCA (decisao do autor, 17/10/2026); IPCA = Macro do grupo (H6:M6), 2032-33 = 2031
            ipca=[0.051, 0.046, 0.040, 0.038, 0.038, 0.038, 0.038, 0.038], reaj=1)

inv = {}
for r in csv.DictReader(open(CSV, encoding="utf-8")):
    if r["uf"] in UFS + ["7 UF"] and r["servico"] == "total":
        inv[(r["cenario"], r["uf"])] = [float(r[str(a)]) for a in ANOS]


def modelo(cen="base", **kw):
    P = dict(BASE, **kw)
    tot = [P["esc"] * sum(inv[(cen, u)][i] for u in UFS) for i in range(8)]
    merc = [x * 1000 * P["rede"] * P["mat"] * P["pvc"] for x in tot]
    sh = [min(P["alvo"], P["s0"] + (P["alvo"] - P["s0"]) * (a - 2025) / P["rampa"]) for a in ANOS]
    idx, x = [], 1.0
    for i in range(8):
        x *= 1 + P["ipca"][i] * P["reaj"]; idx.append(x)
    inc = [merc[i] * (sh[i] - P["s0"]) * idx[i] for i in range(8)]
    ebitda = [x * P["margem"] for x in inc]
    lucro = [x * (1 - P["ir"]) for x in ebitda]
    prazo = [-P["rec_antiga"] * P["dpmr"] / 365] + [0.0] * 7
    gpct = (P["pmr0"] + P["dpmr"] + (P["pme"] - P["pmp"]) * P["cpv"]) / 365 * P["giro_mult"]  # a receita nova tambem tem o prazo novo
    giro = [-(inc[i] - (inc[i - 1] if i else 0)) * gpct for i in range(8)]
    caixa = [lucro[i] + prazo[i] + giro[i] for i in range(8)]
    df = [1 / (1 + P["wacc"]) ** (a - 2025) for a in ANOS]
    acum, c = [], 0
    for x in caixa:
        c += x; acum.append(c)
    return dict(gpct=gpct, tot=tot, merc=merc, idx=idx, sh=sh, inc=inc, ebitda=ebitda, lucro=lucro, prazo=prazo, giro=giro, caixa=caixa,
                acum=acum, df=df, vpl=sum(x * d for x, d in zip(caixa, df)))


def tir(fl):
    f = lambda r: sum(c / (1 + r) ** (i + 1) for i, c in enumerate(fl))
    lo, hi = -0.9, 20.0
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(200):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(lo) * f(m) > 0 else (lo, m)
    return m


def breakeven(chave, lo, hi):
    # bissecao: lo da VPL <= 0, hi da VPL > 0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if modelo(**{chave: m})["vpl"] > 0 else (m, hi)
    return (lo + hi) / 2


b = modelo()
falhas = 0
for i in range(8):  # soma das UF = total do CSV; caixa = lucro + prazo + giro
    if abs(b["tot"][i] - inv[("base", "7 UF")][i]) > 0.06:
        falhas += 1; print("DIVERGE soma UF", ANOS[i], b["tot"][i], inv[("base", "7 UF")][i])
    if abs(b["caixa"][i] - (b["lucro"][i] + b["prazo"][i] + b["giro"][i])) > 1e-9:
        falhas += 1

sint = dict(receita=sum(b["inc"]), ebitda=sum(b["ebitda"]), lucro=sum(b["lucro"]), caixa=sum(b["caixa"]), vpl=b["vpl"],
            tir=tir(b["caixa"]), payback=next(ANOS[i] for i, x in enumerate(b["acum"]) if x > 0))
be = dict(alvo=breakeven("alvo", BASE["s0"], BASE["alvo"]), margem=breakeven("margem", 0.0, 0.5),
          esc=breakeven("esc", 0.0, 1.0))
# tornado: cada premissa no baixo e no alto, o resto na base
TOR = [("Share alvo", "alvo", 0.25, 0.30, "25% / 30%"),
       ("Margem EBITDA do incremental", "margem", 0.171, 0.321, "17,1% (EBITDA 2025) / 32,1% (contribuicao)"),
       ("Investimento previsto", "esc", 0.8, 1.2, "-20% / +20%"),
       ("PVC no material", "pvc", 0.45, 0.65, "45% / 65%"),
       ("Material na rede", "mat", 0.18, 0.28, "18% / 28%"),
       ("Rampa (anos)", "rampa", 4, 1, "4 / 1"),
       ("WACC", "wacc", 0.1755, 0.1355, "17,55% / 13,55%"),
       ("Capital de giro da receita nova", "giro_mult", 1.25, 0.75, "+25% / -25%"),
       ("Prazo a mais (dias)", "dpmr", 20.0, 5.5, "20 / 5,5"),
       ("Reajuste do preco pelo IPCA", "reaj", 0, 1, "sem / com")]
tornado = [[n, round(modelo(**{k: lo})["vpl"], 1), round(modelo(**{k: hi})["vpl"], 1), txt] for n, k, lo, hi, txt in TOR]
tornado.sort(key=lambda x: -abs(x[2] - x[1]))
cen = [[c, round(sum(m["tot"]), 1), round(sum(m["inc"]), 1), round(sum(m["lucro"]), 1), round(sum(m["caixa"]), 1),
        round(m["vpl"], 1)] for c, m in ((c, modelo(cen=c)) for c in ["bear", "base", "bull"])]

r1 = lambda xs: [round(x, 1) for x in xs]
for n in ["tot", "merc", "inc", "ebitda", "lucro", "giro", "caixa", "acum"]:
    print(n, r1(b[n]))
print("sintese", {k: round(v, 3) if isinstance(v, float) else v for k, v in sint.items()})
print("breakeven", {k: round(v, 4) for k, v in be.items()})
print("cenarios", cen)
print("tornado", tornado)
json.dump(dict(P=BASE, base=b, sint=sint, be=be, cen=cen, tornado=tornado),
          open(SAIDA / "f40_build_up_resultado.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("falhas", falhas)
sys.exit(1 if falhas else 0)
