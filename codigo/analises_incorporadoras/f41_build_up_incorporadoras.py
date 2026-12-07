# Fase 41 (18/10/2026): tese de incorporadoras no Sul e no Sudeste, 2026-2033. Mesma estrutura da de saneamento (f40_build_up_receita.py).
# Cadeia: VGV lancado (MCMV e demais padroes) -> custo de obra -> tubo e conexao de PVC -> mercado no Sul e Sudeste -> share com rampa
# -> receita (com reajuste pelo IPCA) -> EBITDA -> lucro -> prazo e capital de giro -> caixa -> VPL.
# Premissas comuns com saneamento (decisoes do autor): margem do incremental 22,8%, IR e CSLL 24,3%, +9 dias de prazo, rampa de 2 anos,
# preco reajustado pelo IPCA, WACC 15,55%, share alvo 27,5%.
import json, sys
from pathlib import Path

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
SAIDA = RAIZ / "teses_finais/Brasil/dados/incorporadoras"
SAIDA.mkdir(parents=True, exist_ok=True)
ANOS = list(range(2026, 2034))

H = dict(  # historico (CBIC 4T2025 p.13, 26, 27; Tigre DFP; conversa com a CFO)
    vgv={2023: 173.0, 2024: 233.0, 2025: 292.3},              # VGV lancado, R$ bi nominais
    unid={2023: 324712, 2024: 409594, 2025: 453005},          # unidades lancadas
    mcmv_unid={2024: 198146, 2025: 224842},
    rec_br={2023: 2750.6, 2024: 2946.926, 2025: 2983.189},    # receita Tigre Brasil, R$ mi (2023 na base da DFP 2024)
)
BASE = dict(
    custo_obra=0.50,            # custo de construcao / VGV (criterio de viabilidade: obra <= 50% do VGV, PUC-Rio; Tenda margem bruta 34-37%)
    tubo=10700 / (291.8e3 / 0.45),  # tubo e conexao / custo da obra = setor 10,7 bi / producao da construcao 649 bi (Fase 11) = 1,65%
    mix=0.16,                   # incorporadoras na receita Brasil da Tigre (conversa com a CFO)
    sse=(220.0 + 89.7) / 426.26,  # Sul + Sudeste nas vendas de 2025 (CBIC 4T2025): 72,7%
    ticket_mcmv=260.0,          # R$ mil por unidade MCMV [premissa: Tenda 238,7; Cury 336,4 no 4T25]
    alvo=2946.926 / 10700,      # share da Tigre no setor (2024)
    rampa=2, margem=0.22800117123629604, ir=0.243, dpmr=9.0,
    pmr0=60.937052035823136, pme=88.92319961750007, pmp=58.06065112110186, cpv=2869543 / 4928547, giro_mult=1.0,
    wacc=0.1555, esc=1.0, reaj=1,
    ipca=[0.051, 0.046, 0.040, 0.038, 0.038, 0.038, 0.038, 0.038],
    # motor de crescimento (volume): 2026 pelo funding (FGTS habitacao: orcamento 144,5 / realizado 137,6 = +5,0%, Conselho Curador;
    # SBPE: +18%, projecao ABECIP); de 2027 a 2033 o volume cresce 7,4% a.a. no base (unidades lancadas 2021-2025, CBIC: 340.588 ->
    # 453.005), 13,6% a.a. no bull (VGV lancado 2021-2025 acima do IPCA: 145 -> 292,3 bi, IPCA acumulado 1,209) e 3% a.a. no bear
    # (ABRAINC/FGV: formacao de familias), com o MCMV -20%. Preco: IPCA (reaj). Decisao do autor (18/10/2026): 2% e 3% sao baixos demais.
    fgts26=144.5 / 137.6, sbpe26=1.18,
    pib=[0.017, 0.012, 0.016, 0.016, 0.016, 0.016, 0.016, 0.016], g_base=(453005 / 340588) ** 0.25 - 1, g_bull=(292.3 / 145 / (1.0578 * 1.0462 * 1.0483 * 1.0426)) ** 0.25 - 1, g_bear=0.03,
)


def mercado_hist(ano, P=BASE):
    return H["vgv"][ano] * 1000 * P["custo_obra"] * P["tubo"]


def share_hist(ano, P=BASE):
    return H["rec_br"][ano] * P["mix"] / mercado_hist(ano, P)


def modelo(cen="base", **kw):
    P = dict(BASE, **kw)
    s0 = H["rec_br"][2025] * P["mix"] / mercado_hist(2025, P)
    vgv_mcmv25 = H["mcmv_unid"][2025] * P["ticket_mcmv"] / 1e6        # R$ bi
    vgv_dem25 = H["vgv"][2025] - vgv_mcmv25
    g = {"bear": [P["g_bear"]] * 8, "bull": [P["g_bull"]] * 8}.get(cen, [P["g_base"]] * 8)

    def serie(i26, corte=1.0):
        s, x = [], i26
        for i in range(8):
            if i: x *= 1 + g[i]
            s.append(x * (corte if i else 1.0))
        return s
    if cen == "bear":   # SBPE nao cresce em 2026 e o MCMV cai 20% a partir de 2027 (risco eleitoral)
        f_m, f_d = serie(P["fgts26"], 0.8), serie(1.0)
    elif cen == "bull":  # volume cresce 3% a.a. (ABRAINC/FGV)
        f_m, f_d = serie(P["fgts26"]), serie(P["sbpe26"])
    else:
        f_m, f_d = serie(P["fgts26"]), serie(P["sbpe26"])
    mcmv = [P["esc"] * vgv_mcmv25 * P["sse"] * x for x in f_m]
    dem = [P["esc"] * vgv_dem25 * P["sse"] * x for x in f_d]
    vgv = [a + b for a, b in zip(mcmv, dem)]
    merc = [x * 1000 * P["custo_obra"] * P["tubo"] for x in vgv]
    idx, x = [], 1.0
    for i in range(8):
        x *= 1 + P["ipca"][i] * P["reaj"]; idx.append(x)
    sh = [min(P["alvo"], s0 + (P["alvo"] - s0) * (a - 2025) / P["rampa"]) for a in ANOS]
    inc = [merc[i] * (sh[i] - s0) * idx[i] for i in range(8)]
    ebitda = [v * P["margem"] for v in inc]
    lucro = [v * (1 - P["ir"]) for v in ebitda]
    rec_antiga = H["rec_br"][2025] * P["mix"]
    prazo = [-rec_antiga * P["dpmr"] / 365] + [0.0] * 7
    gpct = (P["pmr0"] + P["dpmr"] + (P["pme"] - P["pmp"]) * P["cpv"]) / 365 * P["giro_mult"]
    giro = [-(inc[i] - (inc[i - 1] if i else 0)) * gpct for i in range(8)]
    caixa = [lucro[i] + prazo[i] + giro[i] for i in range(8)]
    df = [1 / (1 + P["wacc"]) ** (a - 2025) for a in ANOS]
    acum, c = [], 0
    for v in caixa:
        c += v; acum.append(c)
    return dict(s0=s0, rec_antiga=rec_antiga, gpct=gpct, mcmv=mcmv, dem=dem, vgv=vgv, merc=merc, idx=idx, sh=sh, inc=inc,
                ebitda=ebitda, lucro=lucro, prazo=prazo, giro=giro, caixa=caixa, acum=acum, df=df,
                vpl=sum(v * d for v, d in zip(caixa, df)))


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
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if modelo(**{chave: m})["vpl"] > 0 else (m, hi)
    return (lo + hi) / 2


b = modelo()
falhas = 0
for i in range(8):
    if abs(b["caixa"][i] - (b["lucro"][i] + b["prazo"][i] + b["giro"][i])) > 1e-9:
        falhas += 1
if not 0.15 <= b["s0"] <= 0.275:
    falhas += 1; print("share fora da faixa", b["s0"])
hist = {a: dict(mercado=mercado_hist(a), receita=H["rec_br"][a] * BASE["mix"], share=share_hist(a)) for a in (2023, 2024, 2025)}
sint = dict(receita=sum(b["inc"]), ebitda=sum(b["ebitda"]), lucro=sum(b["lucro"]), caixa=sum(b["caixa"]), vpl=b["vpl"],
            tir=tir(b["caixa"]), payback=next((ANOS[i] for i, v in enumerate(b["acum"]) if v > 0), None))
be = dict(alvo=breakeven("alvo", b["s0"], BASE["alvo"]), margem=breakeven("margem", 0.0, 0.5), esc=breakeven("esc", 0.0, 1.0))
TOR = [("Margem EBITDA do incremental", "margem", 0.171, 0.321, "17,1% / 32,1%"),
       ("Share alvo", "alvo", 0.25, 0.30, "25% / 30%"),
       ("Custo de obra / VGV", "custo_obra", 0.40, 0.60, "40% / 60%"),
       ("VGV previsto", "esc", 0.8, 1.2, "-20% / +20%"),
       ("Crescimento do volume 2027-33", "g_base", 0.03, 0.136, "3% / 13,6% a.a."),
       ("Rampa (anos)", "rampa", 4, 1, "4 / 1"),
       ("Prazo a mais (dias)", "dpmr", 20.0, 5.5, "20 / 5,5"),
       ("Capital de giro da receita nova", "giro_mult", 1.25, 0.75, "+25% / -25%"),
       ("WACC", "wacc", 0.1755, 0.1355, "17,55% / 13,55%"),
       ("Reajuste do preco pelo IPCA", "reaj", 0, 1, "sem / com")]
tornado = sorted([[n, round(modelo(**{k: lo})["vpl"], 1), round(modelo(**{k: hi})["vpl"], 1), t] for n, k, lo, hi, t in TOR],
                 key=lambda x: -abs(x[2] - x[1]))
cen = [[c, round(sum(m["vgv"]), 1), round(sum(m["inc"]), 1), round(sum(m["lucro"]), 1), round(sum(m["caixa"]), 1), round(m["vpl"], 1)]
       for c, m in ((c, modelo(cen=c)) for c in ["bear", "base", "bull"])]
# nota: o share de hoje muda com custo_obra; o tornado mostra o efeito total (mercado e share juntos)
r1 = lambda xs: [round(v, 1) for v in xs]
print("historico", {a: {k: round(v, 3) for k, v in d.items()} for a, d in hist.items()})
print("s0", round(b["s0"], 4), "rec_antiga", round(b["rec_antiga"], 1), "giro", round(b["gpct"], 4))
for n in ["mcmv", "dem", "vgv", "merc", "inc", "ebitda", "lucro", "giro", "caixa", "acum"]:
    print(n, r1(b[n]))
print("sintese", {k: round(v, 3) if isinstance(v, float) else v for k, v in sint.items()})
print("breakeven", {k: round(v, 4) for k, v in be.items()})
print("cenarios", cen); print("tornado", tornado)
json.dump(dict(P=BASE, H=H, hist=hist, base=b, sint=sint, be=be, cen=cen, tornado=tornado),
          open(SAIDA / "f41_resultado.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("falhas", falhas)
sys.exit(1 if falhas else 0)
