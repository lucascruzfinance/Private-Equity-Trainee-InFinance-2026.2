"""P2 (Fase 29) - quem presta, quanto investe, em que (rede x tratamento), quanto esta planejado e a matriz demanda x dinheiro
por UF. Entradas: dados/p2_municipios_prestadores.csv (SINISA 2024, base municipal), dados/p1_gap_fisico.csv,
dados/p1_serie_uf.csv e a tabela de planos das operadoras abaixo (PLANOS), cada linha com fonte e conta.
Saidas em dados/: p2_prestadores_uf.csv, p2_investimento_componentes_uf.csv, p2_funding_uf.csv, p2_matriz_uf.csv.
Todo valor planejado e [est] com a conta na coluna 'conta'. Uso: python -I p2_matriz_demanda_dinheiro.py"""
import csv, re, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

D = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste/dados"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
CUSTO_7UF = None  # lido do p1_gap_fisico.csv (R$ por pessoa incorporada 2013-2022, 7 UF)

# grupos confirmados (fonte no P2 §2); o resto fica em 'outras privadas' ou na categoria juridica
GRUPOS = [
    ("Sabesp", r"Companhia de Saneamento B.sico do Estado de S.o Paulo|SABESP"),
    ("Copasa", r"COPASA|Companhia de Saneamento de Minas|COPANOR"),
    ("Sanepar", r"Companhia de Saneamento do Paran|SANEPAR"),
    ("Casan", r"Companhia Catarinense de .guas|CASAN"),
    ("Cesan", r"Companhia Esp.rito.[Ss]antense|CESAN"),
    ("Aegea", r"Companhia Riograndense de Saneamento|CORSAN|.guas do Rio [14]|Prolagos|.guas de Palho.a"),
    ("Iguá", r"Igu. Rio|Paranagu. Saneamento"),
    ("Águas do Brasil", r"Rio\+ Saneamento|.guas de Niter.i|Ju?turna.ba|.guas do Imperador|.guas de Nova Friburgo"),
    ("BRK", r"BRK"),
    ("Cedae", r"Companhia Estadual de .guas e Esgotos"),
]


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def grupo(nome, natureza):
    nome = nome or ""
    achados = [g for g, pat in GRUPOS if re.search(pat, nome, re.I)]
    if len(achados) >= 3:
        return "capital do RJ (Águas do Rio 1 e 4, Iguá, Rio+)"
    if achados:
        return achados[0] if len(achados) == 1 else "+".join(dict.fromkeys(achados))
    nat = natureza or ""
    if not nome.strip():
        return "sem prestador"
    if "privada" in nat and "Associa" not in nat:
        return "outras privadas"
    if any(k in nat for k in ("Autarquia", "Município", "Empresa pública")):
        return "municipal (autarquia, prefeitura ou empresa pública)"
    if "economia mista" in nat:
        return "outra economia mista (municipal)"
    return "outros"


def prestadores(mun):
    out = []
    for uf in UFS:
        m = [x for x in mun if x["uf"] == uf]
        P = sum(fnum(x["pop_total"]) for x in m)
        for serv in ("agua", "esg"):
            acc = defaultdict(lambda: [0.0, 0, 0.0])
            for x in m:
                g = grupo(x[serv + "_prestador"], x[serv + "_natureza"])
                acc[g][0] += fnum(x["pop_total"])
                acc[g][1] += 1
                acc[g][2] += fnum(x[f"inv_{serv}_prestador"])
            for g, (p, n, inv) in sorted(acc.items(), key=lambda kv: -kv[1][0]):
                out.append({"uf": uf, "servico": "água" if serv == "agua" else "esgoto", "grupo": g, "municipios": n,
                            "pop_mi": round(p / 1e6, 3), "pct_pop": round(p / P * 100, 1), "inv_2024_rs_mi": round(inv / 1e6, 1)})
    return out


def componentes(mun):
    out = []
    for uf in UFS:
        m = [x for x in mun if x["uf"] == uf]
        s = lambda k: sum(fnum(x[k]) for x in m) / 1e6  # noqa: E731
        ag = {"captacao_trat": s("inv_agua_captacao_trat"), "distrib": s("inv_agua_distrib"), "outros": s("inv_agua_outros"),
              "repos_distrib": s("inv_agua_repos_distrib"), "ampl_distrib": s("inv_agua_ampl_distrib"), "total": s("inv_agua_prestador")}
        es = {"coleta_transp": s("inv_esg_coleta_transporte"), "trat": s("inv_esg_trat"), "outros": s("inv_esg_outros"),
              "repos_coleta": s("inv_esg_repos_coleta"), "ampl_coleta": s("inv_esg_ampl_coleta"), "total": s("inv_esg_prestador")}
        classif = ag["captacao_trat"] + ag["distrib"] + ag["outros"] + es["coleta_transp"] + es["trat"] + es["outros"]
        rede = ag["distrib"] + es["coleta_transp"]
        out.append({
            "uf": uf, "inv_agua_total_mi": round(ag["total"], 1), "inv_esg_total_mi": round(es["total"], 1),
            "agua_captacao_tratamento_mi": round(ag["captacao_trat"], 1), "agua_distribuicao_mi": round(ag["distrib"], 1),
            "agua_distrib_reposicao_mi": round(ag["repos_distrib"], 1), "agua_distrib_ampliacao_mi": round(ag["ampl_distrib"], 1),
            "agua_outros_mi": round(ag["outros"], 1), "esg_coleta_transporte_mi": round(es["coleta_transp"], 1),
            "esg_coleta_reposicao_mi": round(es["repos_coleta"], 1), "esg_coleta_ampliacao_mi": round(es["ampl_coleta"], 1),
            "esg_tratamento_mi": round(es["trat"], 1), "esg_outros_mi": round(es["outros"], 1),
            "pct_classificado_como_outros": round((ag["outros"] + es["outros"]) / classif * 100, 1) if classif else None,
            "pct_rede_no_classificado": round(rede / (classif - ag["outros"] - es["outros"]) * 100, 1) if classif - ag["outros"] - es["outros"] > 0 else None,
            "pct_reposicao_na_rede": round((ag["repos_distrib"] + es["repos_coleta"]) / rede * 100, 1) if rede else None,
        })
    return out


# ---------- dinheiro planejado 2026-2033 (R$ bi nominais) [est] ----------
PLANOS = [
    # uf, comprador, baixo, alto, conta, fonte
    ("SP", "Sabesp", 66.0, 78.0,
     "plano ~R$ 70 bi 2024-29 (+R$ 8 bi de inflação, S&P) − R$ 6,9 bi (2024) − R$ 15,2 bi (2025) = R$ 48–56 bi em 2026-29; "
     "2030-33: (R$ 260 bi até 2060 − R$ 70 bi) ÷ 31 anos ≈ R$ 6,1 bi/ano × 3–4 anos = R$ 18–22 bi",
     "S&P via Orbis; Agência SP 15/06/2026; transcrição 2T26 (backlog > R$ 40 bi até 2029)"),
    ("SP", "Universaliza SP (146 municípios, leilão previsto 2S26)", 8.0, 17.0,
     "R$ 29 bi de investimento na concessão (Exame/SpaceMoney) × 30–60% executado até 2033 [premissa: leilão em 2026-27, 6–7 anos de obra]",
     "Exame e SpaceMoney (consulta pública prorrogada até 12/06/2026); SPI-SP"),
    ("SP", "municipais e privadas fora da Sabesp (Sanasa, BRK, SAAEs, SPEs)", 9.0, 12.0,
     "SINISA 2024: R$ 1,33 bi/ano fora da Sabesp × 8 anos, ±",
     "SINISA 2024 base municipal (bloco H)"),
    ("RJ", "Águas do Rio 1 e 4 (Aegea)", 10.6, 24.4,
     "baixo = ritmo atual: capex 6M26 R$ 663 mm → ~R$ 1,3 bi/ano × 8 = R$ 10,6 bi; alto = contratado: AdR1 ~R$ 8,3 bi + AdR4 ~R$ 16,1 bi para universalizar (Itaú BBA)",
     "Aegea release 2T26 p.9; Itaú BBA Setorial RJ p.9"),
    ("RJ", "Iguá Rio (bloco 2)", 1.5, 2.5, "~R$ 2,1 bi até 2031 (material de 2022) ≈ R$ 0,2–0,3 bi/ano × 8", "Iguá (material 2022 via busca) — baixa"),
    ("RJ", "Rio+ Saneamento (bloco 3) e demais Águas do Brasil", 2.5, 4.0, "R$ 333,7 mm/ano (NeoFeed) × 8 + Niterói, Petrópolis, Friburgo, Juturnaíba", "NeoFeed — média"),
    ("RJ", "Cedae (produção de água: Novo Guandu)", 4.0, 5.5, "R$ 5 bi até 2029 (Correio da Manhã, 08/2025) + manutenção 2030-33", "Correio da Manhã; RA Cedae 2024 — média"),
    ("RJ", "Prolagos, BRK Macaé, autarquias", 1.0, 2.0, "SINISA 2024 resto do estado × 8, ±", "SINISA 2024"),
    ("MG", "Copasa (Equatorial)", 30.0, 40.0,
     "plano 2026-30 de R$ 21 bi (3,1+3,9+4,8+4,7+4,5) + 2031-33 a R$ 3–6,3 bi/ano; CEO: pode chegar a R$ 40 bi",
     "ADVFN 12/2025; O Tempo 18/07/2026; release 2T26 (capex 1S26 R$ 1,54 bi)"),
    ("MG", "autarquias e privadas municipais (DMAE Uberlândia, Cesama, SAAEs)", 2.0, 3.0, "SINISA 2024 fora da Copasa ≈ R$ 0,3 bi/ano × 8", "SINISA 2024"),
    ("ES", "Cesan", 3.0, 4.0, "R$ 1,7 bi até 2029 (RI 2024) + ~R$ 0,5 bi/ano em 2030-33", "Cesan, Relatório Integrado 2024"),
    ("ES", "PPPs de esgoto da Cesan (GS Inima, Acciona) e Ambiental Serra/Vila Velha/Cariacica (Aegea)", 2.0, 3.5,
     "PPP 2025: R$ 6,7 bi em 25 anos (capex + opex) × 30–50% de capex até 2033 [premissa]", "Governo do ES; Folha Vitória"),
    ("ES", "SAAEs e BRK Cachoeiro", 0.5, 1.0, "SINISA 2024 × 8, ±", "SINISA 2024"),
    ("PR", "Sanepar (inclui R$ 2,5 bi de parcerias)", 20.0, 23.0,
     "R$ 13,1 bi em 2026-30 (2,6+2,4+2,2+3,0+2,9) + 2031-33 a R$ 2,3–3,3 bi/ano", "Moody's Local 13/03/2026 p.4-5; release 2T26"),
    ("PR", "Paranaguá (Iguá) e autarquias", 0.5, 1.0, "SINISA 2024 × 8, ±", "SINISA 2024"),
    ("SC", "Casan", 4.8, 6.0, "R$ 745 mm em 2025 (recorde); Moody's 2025: ~R$ 600 mm/ano em 2025-28 → R$ 0,6–0,75 bi × 8", "Casan RA 2025 via imprensa; Moody's Local 04/2025"),
    ("SC", "Águas de Joinville, SAMAEs, BRK Blumenau, Aegea (Palhoça, Brusque) e SPEs", 3.0, 4.5,
     "SINISA 2024: R$ 0,3 bi/ano fora da Casan × 8 + CAJ R$ 801 mm até 2028", "SINISA 2024; NSC Total"),
    ("RS", "Corsan (Aegea)", 11.0, 14.0, "capex 6M26 R$ 845 mm → ~R$ 1,7 bi/ano × 8 = R$ 13,5 bi; Aegea corta R$ 0,5 bi/ano do grupo em 2026-27",
     "Aegea release 2T26 p.9 e p.5"),
    ("RS", "DMAE Porto Alegre (concessão; leilão previsto 1S27)", 1.5, 3.2, "necessidade de R$ 3,2 bi para universalizar o esgoto de POA (PMSB 2015 corrigido) × 50–100% até 2033",
     "Relatório da Comissão Especial da Câmara de POA (10/2025); BNDES (cronograma)"),
    ("RS", "autarquias e privadas municipais (BRK Uruguaiana, SAMAE Caxias, Sanep)", 1.0, 2.0, "SINISA 2024 fora da Corsan ≈ R$ 0,2 bi/ano × 8", "SINISA 2024"),
]


RISCO = {
    "SP": "baixo: Sabesp a 2,4x DL/EBITDA ajustado (1T26), R$ 17,4 bi em caixa, backlog > R$ 40 bi; risco é de execução (1.500 → 4.000 canteiros) e do leilão do Universaliza SP",
    "RJ": "médio-alto: contratos pedem mais do que o ritmo atual; reequilíbrios e metas em revisão na Agenersa; Aegea com dívida bruta de R$ 63,5 bi e corte de R$ 0,5 bi/ano de capex; Iguá a ~7,5x (S&P, 2026E)",
    "MG": "médio: Copasa privatizada (16/06/2026) e a 2,8x; plano descontinuado na desestatização; 28% da população em contratos que vencem até 2033 e adesão baixa às renovações",
    "ES": "médio: Cesan pública com PPP de esgoto em 43 municípios; 32 municípios (30% da população) sem modelagem (BNDES contratado em 11/2025)",
    "PR": "baixo: Sanepar a 1,0x, 65% do capex com caixa próprio; risco regulatório do precatório (Agepar) e eleição estadual",
    "SC": "alto: Casan pública, R$ 0,6–0,75 bi/ano; concessão do esgoto só em estudo; 15% da população sem prestador de esgoto",
    "RS": "médio-alto: Corsan/Aegea a 1,5x no ativo, mas grupo alavancado e cortando capex; 27% da população sem prestador de esgoto; POA só em 2027",
}


def main():
    mun = list(csv.DictReader(open(D / "p2_municipios_prestadores.csv", encoding="utf-8")))
    gap = {x["uf"]: x for x in csv.DictReader(open(D / "p1_gap_fisico.csv", encoding="utf-8"))}
    serie = {(x["uf"], int(x["ano"])): x for x in csv.DictReader(open(D / "p1_serie_uf.csv", encoding="utf-8"))}
    custo7 = fnum(gap["SP"]["rs_por_pessoa_incorporada_2013_2022_7uf"])
    pr, co = prestadores(mun), componentes(mun)
    fund = [{"uf": u, "comprador": c, "rs_bi_2026_2033_baixo": lo, "rs_bi_2026_2033_alto": hi, "conta": conta, "fonte": fonte}
            for u, c, lo, hi, conta, fonte in PLANOS]
    matriz = []
    for uf in UFS:
        g = gap[uf]
        lo = sum(x["rs_bi_2026_2033_baixo"] for x in fund if x["uf"] == uf)
        hi = sum(x["rs_bi_2026_2033_alto"] for x in fund if x["uf"] == uf)
        p24 = fnum(g["pop_ibge_2024"])
        pes_ct = fnum(g["pessoas_a_ganhar_coleta_e_tratamento_ate_2033"])
        pes_ct_alt = fnum(g["pessoas_a_ganhar_coleta_e_tratamento_alt_ate_2033"])
        pes_ag = fnum(g["pessoas_a_ganhar_agua_ate_2033"])
        pes_col = fnum(g["pessoas_a_ganhar_coleta_ate_2033"])
        gap_pes = pes_ct + pes_ag
        inv_hist = sum(fnum(serie[(uf, a)]["inv_total_rs2024_mi"]) for a in range(2013, 2023)) / 10 / 1e3
        inv_24 = fnum(serie[(uf, 2024)]["inv_total_rs2024_mi"]) / 1e3
        mid = (lo + hi) / 2
        rs_pessoa = mid * 1e9 / gap_pes if gap_pes else None
        # necessidade de referencia [est]: rede nova (agua + coleta) a R$/pessoa + tratamento dos ja coletados a 1/3 desse custo [premissa]
        # alta = base SINISA domicilios e custo das 7 UF (R$ 7,8 mil, teto); baixa = base alternativa e R$ 5 mil [premissa: Sul/ES 2013-22 = R$ 3,1-4,7 mil]
        need_hi = (pes_ag + pes_col) * custo7 / 1e9 + max(pes_ct - pes_col, 0) * custo7 / 3 / 1e9
        need_lo = (pes_ag + pes_col) * 5000 / 1e9 + max(pes_ct_alt - pes_col, 0) * 5000 / 3 / 1e9
        need = (need_hi + need_lo) / 2
        idx = mid / need if need else None
        gap_pct = gap_pes / p24 * 100
        if idx is None:
            q = "n.a."
        elif idx >= 1.5 and gap_pct < 25:
            q = "dinheiro acima da necessidade nova (vai para tratamento, reposição e perdas)"
        elif idx >= 0.9:
            q = "demanda com dinheiro"
        elif idx >= 0.6:
            q = "demanda com dinheiro curto (depende de execução ou de contrato novo)"
        elif idx >= 0.35:
            q = "demanda com dinheiro insuficiente"
        else:
            q = "demanda sem dinheiro"
        matriz.append({
            "uf": uf, "pop_2024_mi": round(p24 / 1e6, 2), "pessoas_gap_ct_mais_agua_mi": round(gap_pes / 1e6, 2),
            "pessoas_gap_ct_alt_mais_agua_mi": round((pes_ct_alt + pes_ag) / 1e6, 2), "gap_pct_pop": round(gap_pct, 1),
            "km_rede_esgoto_nova": round(fnum(g["km_rede_nova_esgoto_est"])), "km_rede_agua_nova": round(fnum(g["km_rede_nova_agua_est"])),
            "necessidade_ref_rs_bi_baixa": round(need_lo, 1), "necessidade_ref_rs_bi_alta": round(need_hi, 1),
            "indice_cobertura_min": round(lo / need_hi, 2) if need_hi else None, "indice_cobertura_max": round(hi / need_lo, 2) if need_lo else None, "dinheiro_planejado_rs_bi_baixo": round(lo, 1), "dinheiro_planejado_rs_bi_alto": round(hi, 1),
            "dinheiro_planejado_rs_bi_ano_medio": round(mid / 8, 2), "inv_medio_2013_2022_rs_bi_ano": round(inv_hist, 2),
            "inv_2024_rs_bi": round(inv_24, 2), "multiplo_sobre_2024": round(mid / 8 / inv_24, 2) if inv_24 else None,
            "rs_planejado_por_pessoa_gap": round(rs_pessoa) if rs_pessoa else None, "indice_cobertura_funding": round(idx, 2) if idx else None,
            "quadrante": q, "risco_do_dinheiro": RISCO[uf],
        })
    for nome, linhas in (("p2_prestadores_uf.csv", pr), ("p2_investimento_componentes_uf.csv", co), ("p2_funding_uf.csv", fund), ("p2_matriz_uf.csv", matriz)):
        with open(D / nome, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
            w.writeheader()
            w.writerows(linhas)
    for x in matriz:
        print(x)
    for x in co:
        print(x)


if __name__ == "__main__":
    main()
