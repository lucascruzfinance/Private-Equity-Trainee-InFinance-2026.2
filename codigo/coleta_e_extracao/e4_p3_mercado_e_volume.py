# -*- coding: utf-8 -*-
"""E4 · P3 — mercado de tubos × volume da Tigre, varejo de materiais por região e sensibilidade a Selic e desemprego.

Fontes (baixadas em 08/10/2026 para 06_dados/web/series_e4/):
  pim_tubos.json  IBGE, PIM-PF, tabela 8885, classe 22.23 "Fabricação de tubos e acessórios de material plástico para uso na
                  construção", número-índice 2022 = 100 (variável 12606), Brasil, mensal 2012–2026.
  pmc_mat.json    IBGE, PMC, tabela 8757, índice de volume de vendas de materiais de construção, 2022 = 100 (variável 7169),
                  Brasil e UFs, mensal 2012–2026.
  s4189.json      BCB SGS 4189, Selic acumulada no mês anualizada (% a.a.).
  s24369.json     BCB SGS 24369, taxa de desocupação, PNAD Contínua (%).
Tigre: volume anual (RA) e trimestral (`Excel_Trainee_Tigre.xlsx`, aba `Trimestral`, linha 28) digitados abaixo.

Uso: python -I e4_p3_mercado_e_volume.py   (imprime as tabelas usadas em E4_P3_autoconstrucao.md)
"""
import json
import statistics as st
from pathlib import Path

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
D = RAIZ / "06_dados" / "web" / "series_e4"

# --- leitura -------------------------------------------------------------------------------------------------------
def ibge(arquivo):
    """{localidade: {aaaamm: valor}}"""
    out = {}
    for res in json.load(open(D / arquivo, encoding="utf-8"))[0]["resultados"]:
        for s in res["series"]:
            nome = s["localidade"]["nome"]
            out[nome] = {k: float(v) for k, v in s["serie"].items() if v not in ("...", "-", "X", "")}
    return out


def bcb(arquivo):
    return {f"{d['data'][6:10]}{d['data'][3:5]}": float(d["valor"]) for d in json.load(open(D / arquivo, encoding="utf-8"))}


pim = ibge("pim_tubos.json")["Brasil"]
pmc = ibge("pmc_mat.json")
selic = bcb("s4189.json")
deso = bcb("s24369.json")


def media_ano(serie, ano, meses=range(1, 13)):
    v = [serie[f"{ano}{m:02d}"] for m in meses if f"{ano}{m:02d}" in serie]
    return st.mean(v) if len(v) == len(list(meses)) else None


def media_tri(serie, ano, tri):
    return media_ano(serie, ano, range(3 * tri - 2, 3 * tri + 1))


ANOS = range(2012, 2026)

# --- 1. Mercado de tubos (PIM-PF 22.23) × volume da Tigre --------------------------------------------------------------
TIGRE_ANO = {2021: 300.781, 2022: 293.696, 2023: 271.967, 2024: 285.165, 2025: 246.022}  # mil t, RA (consolidado)
TIGRE_TRI = {  # t, aba Trimestral linha 28
    (2023, 4): 67590, (2024, 1): 60956, (2024, 2): 72828, (2024, 3): 82074, (2024, 4): 69307,
    (2025, 1): 57217, (2025, 2): 62366, (2025, 3): 67962, (2025, 4): 58477, (2026, 1): 52640, (2026, 2): 64168,
}
print("\n1. Produção de tubos plásticos para construção (PIM-PF 22.23) × volume da Tigre [2021 = 100]")
base_pim = media_ano(pim, 2021)
for a in range(2019, 2026):
    p = media_ano(pim, a)
    t = TIGRE_ANO.get(a)
    print(f"  {a}: PIM {p / base_pim * 100:6.1f}" + (f" | Tigre {t / TIGRE_ANO[2021] * 100:6.1f}" if t else ""))
p26 = media_ano(pim, 2026, range(1, 7))
p25 = media_ano(pim, 2025, range(1, 7))
print(f"  1S26 contra 1S25: PIM {p26 / p25 - 1:+.1%} | Tigre {(52640 + 64168) / (57217 + 62366) - 1:+.1%}")

print("\n   Trimestral, variação contra o mesmo trimestre do ano anterior")
for (a, q), t in TIGRE_TRI.items():
    if (a - 1, q) in TIGRE_TRI:
        pa, pb = media_tri(pim, a, q), media_tri(pim, a - 1, q)
        print(f"  {q}T{str(a)[2:]}: PIM {pa / pb - 1:+6.1%} | Tigre {t / TIGRE_TRI[(a - 1, q)] - 1:+6.1%}")

# --- 2. Varejo de materiais de construção por região (PMC, volume) -----------------------------------------------------
REG = {
    "Nordeste": ["Maranhão", "Piauí", "Ceará", "Rio Grande do Norte", "Paraíba", "Pernambuco", "Alagoas", "Sergipe", "Bahia"],
    "Sudeste": ["Minas Gerais", "Espírito Santo", "Rio de Janeiro", "São Paulo"],
    "Sul": ["Paraná", "Santa Catarina", "Rio Grande do Sul"],
    "Norte": ["Rondônia", "Acre", "Amazonas", "Roraima", "Pará", "Amapá", "Tocantins"],
    "Centro-Oeste": ["Mato Grosso do Sul", "Mato Grosso", "Goiás", "Distrito Federal"],
}
print("\n2. Volume de vendas de materiais de construção no varejo (PMC) [2021 = 100; média simples das UFs da região]")
print("   ano    Brasil " + " ".join(f"{r:>12}" for r in REG))
for a in range(2021, 2026):
    linha = f"  {a}  {media_ano(pmc['Brasil'], a) / media_ano(pmc['Brasil'], 2021) * 100:7.1f} "
    for r, ufs in REG.items():
        vals = [media_ano(pmc[u], a) / media_ano(pmc[u], 2021) * 100 for u in ufs if u in pmc and media_ano(pmc[u], a)]
        linha += f" {st.mean(vals):12.1f}" if vals else f" {'n.d.':>12}"
    print(linha)
f = media_ano(pmc["Brasil"], 2026, range(1, 8)) / media_ano(pmc["Brasil"], 2025, range(1, 8)) - 1
print(f"  jan–jul/26 contra jan–jul/25, Brasil: {f:+.1%}")

# --- 3. Sensibilidade: crescimento anual × Selic e desemprego ----------------------------------------------------------
def corr(x, y):
    mx, my = st.mean(x), st.mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return num / (sum((a - mx) ** 2 for a in x) ** 0.5 * sum((b - my) ** 2 for b in y) ** 0.5)


print("\n3. Correlação (Pearson) do crescimento anual com Selic média e desemprego médio, 2013–2025 (n = 13)")
for nome, serie in [("PIM tubos 22.23", pim), ("PMC materiais (Brasil)", pmc["Brasil"])]:
    g = {a: media_ano(serie, a) / media_ano(serie, a - 1) - 1 for a in range(2013, 2026)}
    anos = sorted(g)
    s0 = [media_ano(selic, a) for a in anos]
    s1 = [media_ano(selic, a - 1) for a in anos]
    d0 = [media_ano(deso, a, range(1, 13)) if a > 2012 else None for a in anos]
    dd = [media_ano(deso, a) - media_ano(deso, a - 1) if a > 2013 else None for a in anos]
    y = [g[a] for a in anos]
    print(f"  {nome}: Selic do ano {corr(s0, y):+.2f} | Selic do ano anterior {corr(s1, y):+.2f} | "
          f"desemprego do ano {corr(d0, y):+.2f} | variação do desemprego (2014–2025) "
          f"{corr([v for v in dd if v is not None], [b for v, b in zip(dd, y) if v is not None]):+.2f}")
print("   Leitura: n pequeno e 2020 (pandemia) pesa; tratar como direção, não como elasticidade.")
