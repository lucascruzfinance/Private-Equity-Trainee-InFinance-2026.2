"""P1 (Fase 29) - o relogio de 2033 por UF (SP, RJ, MG, ES, PR, SC, RS).

Metodo (declarado no P1_marco_passado_e_relogio_2033.md, secao 3):
- NIVEL de partida = SINISA 2024 (ano de referencia 2024, publicado em 12/2025), base populacao/domicilios do SINISA.
- RITMO = SNIS consistente (Painel Saneamento Brasil / Trata Brasil, que reproduz o SNIS), janelas 2012-2022 e 2017-2022.
  Nao se mede ritmo atravessando 2022->2023 (troca SNIS -> SINISA muda a base; ver quebras no CSV da serie).
- Coleta e tratamento (meta de 90%): nivel 2024 = IES0007 (domicilios com coleta e tratamento, SINISA); ritmo = variacao de
  [coleta % da populacao x (esgoto tratado / esgoto coletado)] no SNIS [est].
- Ano de chegada: linear (pp/ano) e saturacao (o gap fecha a taxa constante g estimada na janela). Faixa = min/max.
- Gap fisico ate 2033 com a populacao projetada pelo IBGE (revisao 2024), convertida em domicilios (Censo 2022), ligacoes
  (economias por ligacao, SINISA 2024) e km de rede (metros por ligacao, SINISA 2024) [est].
Saidas em 05_analises_e_teses/teses/saneamento_sul_sudeste/dados/: p1_serie_uf.csv, p1_relogio_2033.csv, p1_gap_fisico.csv,
p1_municipios_gap.csv. Uso: python -I p1_relogio_2033.py
"""
import csv, math, sys
from pathlib import Path
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402

B = RAIZ / "05_analises_e_teses/teses/saneamento_sul_sudeste"
D, F = B / "dados", B / "fontes"
UFS = ["SP", "RJ", "MG", "ES", "PR", "SC", "RS"]
ANO0 = 2024
JANELAS = [(2012, 2022), (2017, 2022)]
REPOSICAO = (0.015, 0.02)  # premissa: renovacao anual da rede (vida util 50 a 65 anos) [est]


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# ---------- leitura ----------
def painel():
    d = {}
    for x in csv.DictReader(open(D / "painel_trata_brasil_uf_2010_2024.csv", encoding="utf-8")):
        d[(x["uf"], x["indicador"], int(x["ano"]))] = fnum(x["valor"])
    return d


def sinisa():
    d = {}
    for x in csv.DictReader(open(D / "sinisa_uf_longo.csv", encoding="utf-8")):
        d[(int(x["ano"]), x["uf"], x["codigo"])] = fnum(x["valor"])
    return d


def projecao():
    wb = openpyxl.load_workbook(F / "ibge_projecoes_2024_tab4_indicadores.xlsx", read_only=True, data_only=True)
    p = {}
    for r in wb.worksheets[0].iter_rows(min_row=8, values_only=True):
        if r and isinstance(r[0], (int, float)) and r[2] in UFS + ["BR"]:
            p[(r[2], int(r[0]))] = float(r[4])
    return p


def censo():
    out = {}
    for x in csv.DictReader(open(D / "censo22_municipios.csv", encoding="utf-8")):
        out.setdefault(x["uf"], []).append(x)
    return out


# ---------- serie historica ----------
def serie(pn):
    linhas = []
    for uf in UFS:
        for a in range(2010, 2025):
            g = lambda k: pn.get((uf, k, a))  # noqa: E731
            pop = g("POP")
            col, tra = g("VOL_ES_COL"), g("VOL_ES_TRATA")
            tc = tra / col if col and tra is not None else None
            ag = g("POP_COM_AG") / pop * 100 if pop and g("POP_COM_AG") else None
            es = g("POP_COM_ES") / pop * 100 if pop and g("POP_COM_ES") else None
            linhas.append({
                "uf": uf, "ano": a, "base": "SNIS" if a <= 2022 else "SINISA",
                "pop": pop, "agua_pct_pop": ag, "coleta_pct_pop": es,
                "tratado_sobre_coletado_pct": tc * 100 if tc is not None else None,
                "coleta_e_tratamento_pct_est": es * tc if es is not None and tc is not None else None,
                "in046_tratado_sobre_agua_consumida_pct": g("VOL_ES_AG"), "perdas_distribuicao_pct": g("IN_PERDA"),
                "km_rede_agua": g("EXTENS_AG"), "km_rede_esgoto": g("EXTENS_ES"),
                "inv_total_rs2024_mi": g("INV_TOT_CTE") / 1e6 if g("INV_TOT_CTE") is not None else None,
                "inv_prestador_rs2024_mi": g("INV_PREST_CTE") / 1e6 if g("INV_PREST_CTE") is not None else None,
                "inv_municipio_rs2024_mi": g("INV_MUN_CTE") / 1e6 if g("INV_MUN_CTE") is not None else None,
                "inv_estado_rs2024_mi": g("INV_EST_CTE") / 1e6 if g("INV_EST_CTE") is not None else None,
                "inv_per_capita_rs2024": g("INV_PC_CTE"),
            })
    return linhas


def idx(linhas):
    return {(x["uf"], x["ano"]): x for x in linhas}


# ---------- relogio ----------
def inclinacao(xs, ys):
    """minimos quadrados: pp por ano."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def chegada(nivel, meta, ritmo_pp, g):
    """anos de chegada linear e por saturacao a partir de ANO0; None = nao chega ate 2100."""
    if nivel >= meta:
        return ANO0, ANO0
    lin = ANO0 + (meta - nivel) / ritmo_pp if ritmo_pp and ritmo_pp > 0 else None
    gap0, gapm = 100 - nivel, 100 - meta
    sat = ANO0 + math.log(gapm / gap0) / math.log(1 - g) if g and 0 < g < 1 else None
    lim = lambda y: round(y, 1) if y is not None and y <= 2100 else None  # noqa: E731
    return lim(lin), lim(sat)


def relogio(S, si):
    out = []
    ind = [
        ("agua", 99.0, "agua_pct_pop", lambda uf: si.get((ANO0, uf, "IAG0001")), "SINISA 2024 IAG0001 (% pop total com rede de agua)"),
        ("coleta", 90.0, "coleta_pct_pop", lambda uf: si.get((ANO0, uf, "IES0001")), "SINISA 2024 IES0001 (% pop total com rede coletora)"),
        ("coleta_e_tratamento", 90.0, "coleta_e_tratamento_pct_est", lambda uf: si.get((ANO0, uf, "IES0007")),
         "SINISA 2024 IES0007 (% domicilios com coleta e tratamento)"),
        ("perdas", 25.0, "perdas_distribuicao_pct", lambda uf: si.get((ANO0, uf, "IAG2013")), "SINISA 2024 IAG2013 (perdas totais na distribuicao)"),
    ]
    for uf in UFS:
        for nome, meta, col, f_nivel, base_nivel in ind:
            nivel = f_nivel(uf)
            linha = {"uf": uf, "indicador": nome, "meta_2033": meta, "nivel_2024": nivel, "base_nivel": base_nivel}
            for (a0, a1) in JANELAS:
                anos = [a for a in range(a0, a1 + 1) if S[(uf, a)][col] is not None]
                ys = [S[(uf, a)][col] for a in anos]
                r = inclinacao(anos, ys)  # pp/ano por regressao na janela (robusto a um ano ruim)
                if nome == "perdas":  # meta e um teto: o gap e (nivel - 25); ritmo positivo = perdas caindo
                    r = -r
                    linha[f"ritmo_pp_ano_{a0}_{a1}"] = round(r, 2)
                    lin = ANO0 + (nivel - meta) / r if r > 0 and nivel > meta else (ANO0 if nivel <= meta else None)
                    linha[f"ano_linear_{a0}_{a1}"] = round(lin, 1) if lin and lin <= 2100 else None
                    linha[f"ano_saturacao_{a0}_{a1}"] = None
                    continue
                # saturacao: regressao de ln(100 - x) no tempo -> taxa g de fechamento do gap
                lg = inclinacao(anos, [math.log(100 - y) for y in ys]) if all(y < 100 for y in ys) else None
                g = 1 - math.exp(lg) if lg is not None and lg < 0 else None
                lin, sat = chegada(nivel, meta, r, g)
                linha[f"ritmo_pp_ano_{a0}_{a1}"] = round(r, 2)
                linha[f"g_saturacao_{a0}_{a1}"] = round(g, 4) if g is not None else None
                linha[f"ano_linear_{a0}_{a1}"] = lin
                linha[f"ano_saturacao_{a0}_{a1}"] = sat
            if nome == "coleta_e_tratamento":  # base alternativa: populacao com rede x (tratado / coletado)
                alt = si.get((ANO0, uf, "IES0001")) * si.get((ANO0, uf, "IES2004")) / 100
                linha["nivel_2024_alt_pop_x_tratado"] = round(alt, 2)
                r12 = linha[f"ritmo_pp_ano_{JANELAS[0][0]}_{JANELAS[0][1]}"]
                linha["ano_linear_2012_2022_nivel_alt"] = round(ANO0 + (meta - alt) / r12, 1) if r12 > 0 and alt < meta and ANO0 + (meta - alt) / r12 <= 2100 else (ANO0 if alt >= meta else None)
                linha["ritmo_necessario_nivel_alt"] = round(max(meta - alt, 0) / (2033 - ANO0), 2)
            falta = (nivel - meta) if nome == "perdas" else (meta - nivel)
            nec = max(falta, 0) / (2033 - ANO0)
            linha["ritmo_necessario_pp_ano"] = round(nec, 2)
            rh = linha[f"ritmo_pp_ano_{JANELAS[0][0]}_{JANELAS[0][1]}"]
            linha["multiplo_sobre_historico_2012_2022"] = round(nec / rh, 1) if rh and rh > 0 and nec > 0 else None
            anos = [linha.get(f"ano_{t}_{a0}_{a1}") for t in ("linear", "saturacao") for (a0, a1) in JANELAS]
            anos = [a for a in anos if a is not None]
            linha["ano_chegada_min"] = min(anos) if anos else None
            linha["ano_chegada_max"] = max(anos) if anos else None
            linha["anos_validos_de_4"] = len(anos)
            out.append(linha)
    return out


# ---------- gap fisico ----------
def gap_fisico(S, si, proj, pn):
    out = []
    for uf in UFS:
        p24, p33, p40 = proj[(uf, 2024)], proj[(uf, 2033)], proj[(uf, 2040)]
        pop_si = si[(ANO0, uf, "DFE0001")]
        # niveis do SINISA 2024 aplicados a populacao do IBGE de 2024 (mesma base da projecao de 2033)
        pag = si[(ANO0, uf, "IAG0001")] / 100 * p24          # pop com agua
        pes = si[(ANO0, uf, "IES0001")] / 100 * p24          # pop com rede coletora
        pct = si[(ANO0, uf, "IES0007")] / 100 * p24          # pop com coleta e tratamento [est: % de domicilios]
        mor_dom = pn[(uf, "POP", 2022)] / pn[(uf, "MORADIA", 2022)]  # moradores por domicilio (Painel, 2022)
        econ_lig_e, m_lig_e = si[(ANO0, uf, "IES1002")], si[(ANO0, uf, "IES1001")]
        econ_lig_a, m_lig_a = si[(ANO0, uf, "IAG1002")], si[(ANO0, uf, "IAG1001")]
        lig = lambda pessoas, econ: pessoas / mor_dom / econ  # noqa: E731
        p_ag = max(0.99 * p33 - pag, 0)
        p_col = max(0.90 * p33 - pes, 0)
        p_ct = max(0.90 * p33 - pct, 0)
        pct_alt = si[(ANO0, uf, "IES0001")] * si[(ANO0, uf, "IES2004")] / 1e4 * p24  # base alternativa [est]
        p_ct_alt = max(0.90 * p33 - pct_alt, 0)
        p_trat_sem_rede = max(min(pes - pct, p_ct), 0)  # coletado hoje sem tratamento: obra de tratamento, nao rede nova
        l_ag, l_col = lig(p_ag, econ_lig_a), lig(p_col, econ_lig_e)
        km_ag, km_col = l_ag * m_lig_a / 1000, l_col * m_lig_e / 1000
        # historico de km por ano (SNIS 2012-2022) e rede atual (SINISA 2024)
        dka = (S[(uf, 2022)]["km_rede_agua"] - S[(uf, 2012)]["km_rede_agua"]) / 10
        dke = (S[(uf, 2022)]["km_rede_esgoto"] - S[(uf, 2012)]["km_rede_esgoto"]) / 10
        km_ag24, km_es24 = si[(ANO0, uf, "GTA1102")], si[(ANO0, uf, "GTE1001")]
        rep_lo, rep_hi = [(km_ag24 + km_es24) * t for t in REPOSICAO]
        out.append({
            "uf": uf, "pop_ibge_2024": p24, "pop_ibge_2033": p33, "pop_ibge_2040": p40,
            "cresc_pop_2024_2033_pct": (p33 / p24 - 1) * 100,
            "pop_sinisa_2024": pop_si, "pop_atendida_agua_2024": pag, "pop_atendida_coleta_2024": pes,
            "pop_coleta_e_tratamento_2024_est": pct, "moradores_por_domicilio": mor_dom,
            "pessoas_a_ganhar_agua_ate_2033": p_ag, "pessoas_a_ganhar_coleta_ate_2033": p_col,
            "pessoas_a_ganhar_coleta_e_tratamento_ate_2033": p_ct,
            "pessoas_a_ganhar_coleta_e_tratamento_alt_ate_2033": p_ct_alt,
            "  das_quais_ja_coletadas_sem_tratamento": p_trat_sem_rede,
            "ligacoes_novas_agua_est": l_ag, "ligacoes_novas_esgoto_est": l_col,
            "m_por_ligacao_agua": m_lig_a, "m_por_ligacao_esgoto": m_lig_e,
            "km_rede_nova_agua_est": km_ag, "km_rede_nova_esgoto_est": km_col,
            "km_por_ano_necessario_agua_2025_2033": km_ag / 9, "km_por_ano_necessario_esgoto_2025_2033": km_col / 9,
            "km_por_ano_historico_agua_2012_2022": dka, "km_por_ano_historico_esgoto_2012_2022": dke,
            "km_rede_agua_2024": km_ag24, "km_rede_esgoto_2024": km_es24,
            "km_reposicao_ano_min_est": rep_lo, "km_reposicao_ano_max_est": rep_hi,
        })
    return out


def custo_unitario(S):
    """R$ de 2024 investidos por pessoa incorporada (agua + esgoto) no SNIS 2012-2022, por UF e no conjunto [est]."""
    out, tot_i, tot_p = {}, 0.0, 0.0
    for uf in UFS:
        inv = sum(S[(uf, a)]["inv_total_rs2024_mi"] or 0 for a in range(2013, 2023)) * 1e6
        dp = 0.0
        for col in ("agua_pct_pop", "coleta_pct_pop"):
            dp += S[(uf, 2022)][col] / 100 * S[(uf, 2022)]["pop"] - S[(uf, 2012)][col] / 100 * S[(uf, 2012)]["pop"]
        out[uf] = (inv, dp, inv / dp if dp > 0 else None)
        tot_i += inv
        tot_p += dp
    out["7UF"] = (tot_i, tot_p, tot_i / tot_p)
    return out


def municipios(cen):
    out = []
    f = lambda v: float(v) if v not in ("", "None", None) else 0.0  # noqa: E731
    for uf in UFS:
        for x in cen[uf]:
            T = f(x["esg|Total"])
            if not T:
                continue
            rede = f(x["esg|Rede geral ou pluvial"])
            fl = f(x["esg|Fossa séptica ou fossa filtro ligada à rede"])
            ag = f(x["agua|Possui ligação à rede geral e a utiliza como forma principal"]) / f(x["agua|Total"]) if f(x["agua|Total"]) else None
            pct = (rede + fl) / T
            out.append({"uf": uf, "cod_ibge": x["cod_ibge"], "municipio": x["municipio"], "domicilios_2022": T,
                        "pct_rede_geral_ou_pluvial": rede / T * 100, "pct_rede_mais_fossa_ligada": pct * 100,
                        "pct_agua_rede_geral": ag * 100 if ag is not None else None,
                        "domicilios_faltando_ate_90pct": max(0.9 * T - (rede + fl), 0)})
    return out


def grava(nome, linhas):
    with open(D / nome, "w", newline="", encoding="utf-8") as fh:
        campos = []
        for l in linhas:
            campos += [k for k in l if k not in campos]
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)


def main():
    pn, si, proj, cen = painel(), sinisa(), projecao(), censo()
    serie_l = serie(pn)
    S = idx(serie_l)
    rel = relogio(S, si)
    gap = gap_fisico(S, si, proj, pn)
    cu = custo_unitario(S)
    for g in gap:
        inv, dp, c = cu[g["uf"]]
        g["rs_por_pessoa_incorporada_2013_2022_uf"] = c
        g["rs_por_pessoa_incorporada_2013_2022_7uf"] = cu["7UF"][2]
        pessoas = g["pessoas_a_ganhar_agua_ate_2033"] + g["pessoas_a_ganhar_coleta_ate_2033"]
        g["gap_rs_bi_custo_uf_est"] = pessoas * c / 1e9 if c else None
        g["gap_rs_bi_custo_7uf_est"] = pessoas * cu["7UF"][2] / 1e9
        g["inv_medio_rs2024_bi_ano_2013_2022"] = inv / 10 / 1e9
        g["inv_rs2024_bi_2024"] = S[(g["uf"], 2024)]["inv_total_rs2024_mi"] / 1e3
    mun = municipios(cen)
    grava("p1_serie_uf.csv", serie_l)
    grava("p1_relogio_2033.csv", rel)
    grava("p1_gap_fisico.csv", gap)
    grava("p1_municipios_gap.csv", sorted(mun, key=lambda m: -m["domicilios_faltando_ate_90pct"]))
    print("ok:", len(serie_l), len(rel), len(gap), len(mun))


if __name__ == "__main__":
    main()
