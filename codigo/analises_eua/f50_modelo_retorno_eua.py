"""F50: modelo incremental de turnaround da Tigre USA, 2026-2033 (versao F50b, 20/10/2026).

Tres decisoes, cinco alavancas:
  1. Portfolio e fabricas  = especializacao industrial + complexidade e SKU
  2. Entrega no prazo      = S&OP e servico + estoque regional + logistica e planejamento
  3. Venda cruzada         = linhas Tigre no canal Dura e Dura no canal Tigre, marcas separadas

Gera CSV/JSON e as operacoes do Excel_Trainee_Tigre.xlsx (aba EUA_Operacao e bloco F50 da E5_Deck). O workbook
e alterado apenas pelo patch COM f50_aplica_excel_com.ps1; este script nao abre o XLSX.

Decisoes do autor (20/10/2026): o pacote precisa levar o lucro liquido recorrente ao positivo e faze-lo crescer; o
caso-base captura ate 90% do benchmark; a venda cruzada precisa gerar retorno, com proxy realista e marcas separadas.
Proxy da venda cruzada: RWC comprando EZ-FLO (hidraulica nos EUA, 2021), sinergia de receita implicita no multiplo.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "teses_finais" / "EUA" / "dados"
DATA.mkdir(parents=True, exist_ok=True)

YEARS = list(range(2026, 2034))
FULL_YEAR = 2030  # primeiro ano com as tres decisoes em 100%
FX_CLOSE_2025 = 5.5024
WACC_USD = 0.105
TAX_RATE = 0.25
NOMINAL_GROWTH = 0.02
CONTRIBUTION_MARGIN = 0.321
NWC_RATIO = 0.241
COGS_RATIO_USA_2022 = 440.396 / 795.102
DIO_PROXY = 88.9
LOGISTICS_POOL_RATIO = 0.024
CARRYING_COST = 0.10
RAMP = [0.10, 0.60, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
CROSS_RAMP = [0.0, 0.0, 1 / 3, 2 / 3, 1.0, 1.0, 1.0, 1.0]  # depois do gate de servico (mes 18), tres anos como na RWC
INVENTORY_CUM_RAMP = [0.20, 0.70, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
ONE_OFF_TIMING = {"default": [0.60, 0.40] + [0.0] * 6, "cross_sell": [0.0, 0.50, 0.50] + [0.0] * 5}
INVENTORY_TRANSITION_RATIO = 0.20

# Proxy da venda cruzada: RWC + EZ-FLO (apresentacao da aquisicao, 2021; relatorio anual RWC FY2022).
RWC_PRICE = 325.0          # US$ mi, p.5
EZFLO_EBITDA_LTM = 27.0    # US$ mi, EBITDA ajustado LTM jul/21, p.22
RWC_MULT_SYNERGY = 7.0     # x EBITDA com sinergias de receita e custo no ano 3, p.5
RWC_COST_SYNERGY = 10.0    # US$ mi no ano 3, p.24
RWC_AMERICAS_FY22 = 791.0  # US$ mi, relatorio anual FY2022, carta do chairman
EZFLO_IN_FY22 = 124.8      # US$ mi de EZ-FLO dentro das vendas FY2022 (meados de nov a jun), p.27
EZFLO_REVENUE_LTM = 169.0  # US$ mi, receita LTM jul/21, p.22
CROSS_SELL_SYNERGY_EBITDA = RWC_PRICE / RWC_MULT_SYNERGY - EZFLO_EBITDA_LTM - RWC_COST_SYNERGY
CROSS_SELL_COMBINED_REVENUE = RWC_AMERICAS_FY22 - EZFLO_IN_FY22 + EZFLO_REVENUE_LTM
CROSS_SELL_PROXY = CROSS_SELL_SYNERGY_EBITDA / CROSS_SELL_COMBINED_REVENUE  # EBITDA sobre receita combinada

# F50e (21/10/2026). Receita 2026 = 2025 x (1S26 / 1S25), que corrige a sazonalidade (1S = 56,5% da receita de 2025). EBITDA 2026 sem decisao =
# EBITDA realizado no 1S26 + 2S26 estimado (o 1S26 menos a receita a menos do 2S vezes a margem de contribuicao). Nao anualiza o semestre forte
# (que dava 10,9%) nem volta a 2024 (5,4%, que ignorava a melhora ja realizada em 2026).
REVENUE_2026_USD = 573.819 * 271.351 / 324.326 / FX_CLOSE_2025
EBITDA_MARGIN_2024 = 33.400 / 619.367
EBITDA_6M26_BRL = -16.875 - (-17.356) - 2.014 + 31.104
EBITDA_2026_USD = EBITDA_6M26_BRL * 2 / FX_CLOSE_2025
EBITDA_1S26_BRL = -16.875 - (-17.356) - 2.014 + 31.104
REVENUE_2026_BRL = 573.819 * 271.351 / 324.326
BASELINE_EBITDA_MARGIN = (2 * EBITDA_1S26_BRL - (2 * 271.351 - REVENUE_2026_BRL) * CONTRIBUTION_MARGIN) / REVENUE_2026_BRL
DA_MARGIN = 31.104 / 271.351
# F51 (21/10/2026, autor): o caso sem decisao nao pode saltar de EBITDA negativo em 2025 para positivo em 2026. 2026 = receita que cai
# como no 1S26 (-16,3%) com o custo fixo de 2025 (contribuicao - EBITDA ajustado, a PTAX media); a margem sobe em linha reta ate o ritmo
# do 1S26 (BASELINE_EBITDA_MARGIN) no ano cheio e fica nele depois.
REVENUE_2025_USD = 573.819 / 5.5855
EBITDA_2025_USD = -6.1 / 5.5855
FIXED_COST_2025_USD = REVENUE_2025_USD * CONTRIBUTION_MARGIN - EBITDA_2025_USD
MARGIN_2026_NO_DECISION = (REVENUE_2026_USD * CONTRIBUTION_MARGIN - FIXED_COST_2025_USD) / REVENUE_2026_USD
RECOVERY_YEARS = FULL_YEAR - YEARS[0]
BASELINE_MARGINS = [MARGIN_2026_NO_DECISION + (BASELINE_EBITDA_MARGIN - MARGIN_2026_NO_DECISION) * min(i, RECOVERY_YEARS) / RECOVERY_YEARS
                    for i in range(len(YEARS))]
INVENTORY_BASE_USD = REVENUE_2026_USD * COGS_RATIO_USA_2022 * DIO_PROXY / 365
INTEREST_EXPENSE_USD = {
    2026: 17.356 * 2 / FX_CLOSE_2025,
    2027: 36.0 * 0.0549 + 42.55 * 0.0599,
    2028: 36.0 * 0.0549 + 42.55 * 0.0599,
    2029: 42.55 * 0.0599,
    2030: 42.55 * 0.0599,
    2031: 0.0, 2032: 0.0, 2033: 0.0,
}


@dataclass(frozen=True)
class Scenario:
    name: str
    complexity_pp: float
    recovered_revenue_pct: float
    inventory_reduction_pct: float
    logistics_saving_pct: float
    cross_sell_capture: float
    one_off_factor: float
    ramp: tuple[float, ...]
    note: str
    lost_revenue_pct: float = 0.0


SCENARIOS = {
    "downside_25_teto": Scenario("25% do teto", 0.0175, 0.0100, 0.0750, 0.0075, 0.0, 2.36,
                                 (0.00, 0.25, 0.75, 1.00, 1.00, 1.00, 1.00, 1.00),
                                 "25% do teto BCG, sem venda cruzada, custo unico 2,36 vezes o ganho (Myers) e rampa lenta"),
    "conservador_90_piso": Scenario("90% do piso", 0.0180, 0.0180, 0.1350, 0.0180, 0.90, 1.00, tuple(RAMP),
                                    "premissas do Prompt 2 com venda cruzada a 90% da proxy RWC"),
    "50_teto": Scenario("50% do teto", 0.0350, 0.0200, 0.1500, 0.0150, 0.50, 1.00, tuple(RAMP), "50% do teto BCG e da proxy RWC"),
    "base_90_teto": Scenario("Base 90% do teto", 0.0630, 0.0360, 0.2700, 0.0270, 0.90, 1.00, tuple(RAMP),
                             "caso-base: 90% do teto BCG e 90% da proxy RWC; headroom Tigre ainda nao verificado"),
    "100_teto": Scenario("100% do teto", 0.0700, 0.0400, 0.3000, 0.0300, 1.00, 1.00, tuple(RAMP),
                         "sem haircut; limite superior de sensibilidade, nao caso-base"),
}
BASE = SCENARIOS["base_90_teto"]

LEVER_ORDER = ["especializacao", "sku", "servico", "estoque", "logistica", "cross_sell"]
LEVER_LABELS = {
    "especializacao": "Especializacao industrial", "sku": "Complexidade e SKU", "servico": "S&OP, OTIF e fill rate",
    "estoque": "Estoque regional", "logistica": "Logistica e planejamento", "cross_sell": "Venda cruzada Tigre e Dura",
}
DECISIONS = {
    "portfolio": ("Portfolio e fabricas", ["especializacao", "sku"]),
    "entrega": ("Entrega no prazo", ["servico", "estoque", "logistica"]),
    "cross_sell": ("Venda cruzada", ["cross_sell"]),
}


def irr(values: Iterable[float]) -> float | None:
    vals = list(values)
    if not (any(v < 0 for v in vals) and any(v > 0 for v in vals)):
        return None
    f = lambda r: sum(v / (1 + r) ** i for i, v in enumerate(vals))
    lo, hi = -0.999, 20.0
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(300):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def payback_year(values: list[float]) -> int | None:
    cum, neg = 0.0, False
    for year, v in zip(YEARS, values):
        cum += v
        neg = neg or cum < 0
        if neg and cum >= 0:
            return year
    return YEARS[0] if not neg and sum(values) > 0 else None


def npv(flows: list[float]) -> float:
    return sum(v / (1 + WACC_USD) ** (i + 1) for i, v in enumerate(flows))


def lever_pp(s: Scenario) -> dict[str, float]:
    # Os 48,6 bps de especializacao sao componente da margem de complexidade, nunca somados por fora.
    spec = min(0.00486, s.complexity_pp)
    release = INVENTORY_BASE_USD * s.inventory_reduction_pct
    return {
        "especializacao": spec,
        "sku": max(0.0, s.complexity_pp - spec),
        "servico": s.recovered_revenue_pct * CONTRIBUTION_MARGIN,
        "estoque": release * CARRYING_COST / REVENUE_2026_USD,
        "logistica": LOGISTICS_POOL_RATIO * s.logistics_saving_pct,
        "cross_sell": CROSS_SELL_PROXY * s.cross_sell_capture,
    }


def calculate(s: Scenario) -> dict[str, Any]:
    pp = lever_pp(s)
    release = INVENTORY_BASE_USD * s.inventory_reduction_pct
    one_off = {k: (release * INVENTORY_TRANSITION_RATIO if k == "estoque" else REVENUE_2026_USD * p * s.one_off_factor)
               for k, p in pp.items()}
    cross_rev_pct = pp["cross_sell"] / CONTRIBUTION_MARGIN
    flows = {k: [] for k in LEVER_ORDER}
    proj: list[dict[str, Any]] = []
    prev = {"servico": 0.0, "cross_sell": 0.0, "lost": 0.0}
    for i, year in enumerate(YEARS):
        rev = REVENUE_2026_USD * (1 + NOMINAL_GROWTH) ** i
        base_ebitda, da = rev * BASELINE_MARGINS[i], -rev * DA_MARGIN
        interest = -INTEREST_EXPENSE_USD[year]
        base_pbt = base_ebitda + da + interest
        base_ni = base_pbt - max(base_pbt, 0) * TAX_RATE
        ramp = {k: (CROSS_RAMP[i] if k == "cross_sell" else s.ramp[i]) for k in LEVER_ORDER}
        ebitda = {k: rev * pp[k] * ramp[k] for k in LEVER_ORDER}
        lost_rev = rev * s.lost_revenue_pct * s.ramp[i]
        ebitda["sku"] -= lost_rev * CONTRIBUTION_MARGIN
        rev_serv = rev * s.recovered_revenue_pct * s.ramp[i]
        rev_cross = rev * cross_rev_pct * CROSS_RAMP[i]
        inc = sum(ebitda.values())
        oo = {k: one_off[k] * ONE_OFF_TIMING["cross_sell" if k == "cross_sell" else "default"][i] for k in LEVER_ORDER}
        rec_ebitda = base_ebitda + inc
        rec_pbt = rec_ebitda + da + interest
        rep_pbt = rec_pbt - sum(oo.values())
        rec_ni = rec_pbt - max(rec_pbt, 0) * TAX_RATE
        rep_ni = rep_pbt - max(rep_pbt, 0) * TAX_RATE
        inv_rel = release * (INVENTORY_CUM_RAMP[i] - (INVENTORY_CUM_RAMP[i - 1] if i else 0.0))
        d_nwc = {"servico": -(rev_serv - prev["servico"]) * NWC_RATIO, "cross_sell": -(rev_cross - prev["cross_sell"]) * NWC_RATIO,
                 "sku": (lost_rev - prev["lost"]) * NWC_RATIO}
        prev = {"servico": rev_serv, "cross_sell": rev_cross, "lost": lost_rev}
        for k in LEVER_ORDER:
            f = ebitda[k] * (1 - TAX_RATE) - oo[k] + d_nwc.get(k, 0.0) + (inv_rel if k == "estoque" else 0.0)
            flows[k].append(f)
        fcff = sum(flows[k][i] for k in LEVER_ORDER)
        proj.append({
            "year": year, "revenue_no_decision_usdm": rev, "recovered_revenue_usdm": rev_serv, "cross_sell_revenue_usdm": rev_cross,
            "lost_revenue_usdm": lost_rev, "revenue_with_decision_usdm": rev + rev_serv + rev_cross - lost_rev,
            "baseline_ebitda_usdm": base_ebitda, "baseline_net_income_usdm": base_ni,
            "ebitda_portfolio_usdm": ebitda["especializacao"] + ebitda["sku"],
            "ebitda_entrega_usdm": ebitda["servico"] + ebitda["estoque"] + ebitda["logistica"],
            "ebitda_cross_sell_usdm": ebitda["cross_sell"], "incremental_ebitda_usdm": inc,
            "recurring_ebitda_usdm": rec_ebitda, "one_off_cost_usdm": sum(oo.values()),
            "recurring_net_income_usdm": rec_ni, "reported_net_income_usdm": rep_ni, "interest_expense_usdm": -interest,
            "inventory_release_usdm": inv_rel, "incremental_fcff_usdm": fcff,
            "gap_net_income_to_zero_usdm": max(-rec_ni, 0.0),
        })
    total = [sum(flows[k][i] for k in LEVER_ORDER) for i in range(len(YEARS))]
    acc = 0.0
    for r, f in zip(proj, total):
        acc += f
        r["cumulative_incremental_fcff_usdm"] = acc
    be = next((int(r["year"]) for r in proj if r["recurring_net_income_usdm"] > 0), None)
    growth_ok = be is not None and all(proj[i]["recurring_net_income_usdm"] > proj[i - 1]["recurring_net_income_usdm"]
                                       for i in range(1, len(proj)))
    fy = YEARS.index(FULL_YEAR)
    levers = []
    for k in LEVER_ORDER:
        levers.append({"lever": k, "lever_label": LEVER_LABELS[k], "steady_state_ebitda_2030_usdm": REVENUE_2026_USD * (1 + NOMINAL_GROWTH) ** fy * pp[k],
                       "one_off_cost_usdm": one_off[k], "inventory_release_usdm": release if k == "estoque" else 0.0,
                       "npv_usdm": npv(flows[k]), "irr": irr(flows[k]), "payback_year": payback_year(flows[k]),
                       "fcff_by_year": dict(zip(YEARS, flows[k]))})
    decisions = []
    for key, (label, members) in DECISIONS.items():
        dflows = [sum(flows[m][i] for m in members) for i in range(len(YEARS))]
        e_full = sum(REVENUE_2026_USD * (1 + NOMINAL_GROWTH) ** fy * pp[m] for m in members)
        if key == "portfolio":
            e_full -= proj[fy]["lost_revenue_usdm"] * CONTRIBUTION_MARGIN
        r_full = {"portfolio": -proj[fy]["lost_revenue_usdm"], "entrega": proj[fy]["recovered_revenue_usdm"],
                  "cross_sell": proj[fy]["cross_sell_revenue_usdm"]}[key]
        decisions.append({"decision": key, "label": label, "revenue_full_year_usdm": r_full, "ebitda_full_year_usdm": e_full,
                          "net_income_full_year_usdm": e_full * (1 - TAX_RATE),
                          "one_off_cost_usdm": sum(one_off[m] for m in members),
                          "inventory_release_usdm": release if key == "entrega" else 0.0,
                          "npv_usdm": npv(dflows), "irr": irr(dflows), "payback_year": payback_year(dflows),
                          "fcff_by_year": dict(zip(YEARS, dflows))})
    return {"scenario": s.name, "note": s.note, "lever_pp": pp, "inventory_release_usdm": release, "projection": proj,
            "lever_returns": levers, "decisions": decisions, "total_flows": total, "npv_usdm": npv(total),
            "npv_brlm": npv(total) * FX_CLOSE_2025, "irr": irr(total), "payback_year": payback_year(total),
            "breakeven_year": be, "post_breakeven_growth_ok": growth_ok, "cumulative_incremental_fcff_usdm": sum(total),
            "cumulative_recurring_net_income_usdm": sum(r["recurring_net_income_usdm"] for r in proj),
            "cumulative_incremental_ebitda_usdm": sum(r["incremental_ebitda_usdm"] for r in proj)}


def min_complexity_for_profit(s: Scenario, year: int) -> float:
    lo, hi = 0.0, 0.07
    for _ in range(60):
        mid = (lo + hi) / 2
        ok = calculate(replace(s, complexity_pp=mid))["projection"][YEARS.index(year)]["recurring_net_income_usdm"] >= 0
        lo, hi = (lo, mid) if ok else (mid, hi)
    return hi


def build_sensitivities(base: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for m in (0.0175, 0.0350, 0.0500, 0.0630, 0.0700):  # pacote inteiro: margem do portfolio x receita perdida na cauda
        for lost in (0.000, 0.010, 0.020, 0.030, 0.050):
            r = calculate(replace(BASE, complexity_pp=m, lost_revenue_pct=lost))
            rows.append({"sensitivity": "package_margin_x_lost_revenue", "row_input": m, "column_input": lost,
                         "npv_usdm": r["npv_usdm"], "breakeven_year": r["breakeven_year"]})
    for cap in (0.0, 0.25, 0.50, 0.90, 1.00):  # venda cruzada x receita recuperada
        for rec in (0.0, 0.018, 0.036):
            r = calculate(replace(BASE, cross_sell_capture=cap, recovered_revenue_pct=rec))
            rows.append({"sensitivity": "cross_sell_x_service", "row_input": cap, "column_input": rec, "npv_usdm": r["npv_usdm"],
                         "breakeven_year": r["breakeven_year"]})
    cases = [("captura do benchmark", "50% do teto", SCENARIOS["50_teto"]), ("captura do benchmark", "100% do teto", SCENARIOS["100_teto"]),
             ("custo unico", "0,5 vez", replace(BASE, one_off_factor=0.5)), ("custo unico", "2,36 vezes", replace(BASE, one_off_factor=2.36)),
             ("rampa", "lenta", replace(BASE, ramp=(0, 0.25, 0.75, 1, 1, 1, 1, 1))), ("rampa", "rapida", replace(BASE, ramp=(0.25, 0.8, 1, 1, 1, 1, 1, 1))),
             ("venda cruzada", "zero", replace(BASE, cross_sell_capture=0.0)), ("venda cruzada", "100% da proxy", replace(BASE, cross_sell_capture=1.0)),
             ("receita perdida na cauda", "3%", replace(BASE, lost_revenue_pct=0.03))]
    for var, bound, sc in cases:
        r = calculate(sc)
        rows.append({"sensitivity": "tornado", "row_input": var, "column_input": bound, "npv_usdm": r["npv_usdm"],
                     "delta_vs_base_usdm": r["npv_usdm"] - base["npv_usdm"], "breakeven_year": r["breakeven_year"]})
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", newline="", encoding="utf-8-sig") as h:
        w = csv.DictWriter(h, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def rnd(v: Any) -> Any:
    if isinstance(v, float):
        return round(v, 10)
    if isinstance(v, dict):
        return {k: rnd(x) for k, x in v.items()}
    if isinstance(v, list):
        return [rnd(x) for x in v]
    return v


def op(a: str, value: Any, *, fmt: str | None = None, fill: str | None = None, bold: bool = False, italic: bool = False,
       color: str | None = None, note: str | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {"a": a, ("f" if isinstance(value, str) and value.startswith("=") else "v"): value}
    for key, val in (("fmt", fmt), ("fill", fill), ("c", color), ("note", note)):
        if val:
            item[key] = val
    if bold:
        item["b"] = 1
    if italic:
        item["i"] = 1
    return item


AZUL, CINZA, AMARELO, VERDE, BRANCO, NAVY = "DDEBF7", "F2F2F2", "FFF2CC", "E2F0D9", "FFFFFF", "1F4E78"
N1, N2, P1 = "#,##0.0;-#,##0.0", "#,##0.00;-#,##0.00", "0.0%"
YC = "CDEFGHIJ"  # colunas 2026-2033 na EUA_Operacao


def build_sheet(base: dict[str, Any], scen: dict[str, dict[str, Any]], sens: list[dict[str, Any]]) -> dict[str, Any]:
    ops: list[dict[str, Any]] = []
    put = lambda a, v, **k: ops.append(op(a, v, **k))
    sec = lambda a, t: put(a, t, bold=True, fill=NAVY, color=BRANCO)

    be = base["breakeven_year"]; bc = YC[YEARS.index(be)]
    put("A1", "Tigre USA — turnaround operacional e retorno, 2021–2033 (F50d)", bold=True, fill=NAVY, color=BRANCO)
    put("A2", "USD milhoes nominais salvo indicacao · base 31/12/2025 · tres decisoes · caso-base = 90% do teto dos benchmarks e 90% da proxy de venda cruzada", italic=True)
    put("A3", "Status limited: a conta fecha, mas headroom por SKU, fabrica, armazem e conta comum Tigre e Dura ainda nao foi medido", bold=True, fill=AMARELO)

    # 1. Historico (linhas 5-18).
    sec("A5", "1. Historico contabil e reconstrucao")
    for c, y in zip("CDEFGH", [2021, 2022, 2023, 2024, 2025, "2026E"]):
        put(f"{c}6", y, bold=True, fill=CINZA)
    put("I6", "Fonte / leitura", bold=True, fill=CINZA)
    hist = [
        (7, "PTAX media ou cambio de traducao", "R$/USD", [5.3956, 5.1655, "=Internacional!B7", "=Internacional!C7", "=Internacional!D7", FX_CLOSE_2025], "2026E usa o cambio de fechamento de 2025; FX nao e ganho operacional"),
        (8, "Receita do segmento", "USD mi", ["=Segmentos!F7/1000/C7", "=Segmentos!G7/1000/D7", "=Segmentos!B67/1000/E7", "=Segmentos!C67/1000/F7", "=Segmentos!D67/1000/G7", "=Segmentos!F67*2/1000/H7"], "2026E anualiza 6M26"),
        (9, "Lucro liquido da controlada", "USD mi", ["=Diagnostico_Advent!B90/1000/C7", "=Diagnostico_Advent!C90/1000/D7", "=Diagnostico_Advent!D90/1000/E7", "=Diagnostico_Advent!E90/1000/F7", "=Diagnostico_Advent!F90/1000/G7", "=-16.875*2/H7"], "controlada; 2026E anualiza a equivalencia de 6M26"),
        (10, "Resultado financeiro", "USD mi", ["=Segmentos!F16/1000/C7", "=Segmentos!G16/1000/D7", "=Segmentos!C51/1000/E7", "=Segmentos!C88/1000/F7", "=Segmentos!D88/1000/G7", "=Segmentos!F88*2/1000/H7"], "nota de segmentos; despesa negativa"),
        (11, "D&A", "USD mi", ["=Segmentos!F11/1000/C7", "=Segmentos!G11/1000/D7", "=-Segmentos!C45/1000/E7", "=-Segmentos!C81/1000/F7", "=-Segmentos!D81/1000/G7", "=-Segmentos!F81*2/1000/H7"], "nota de segmentos; positiva como add-back"),
        (12, "Imposto", "USD mi", ["=Segmentos!F17/1000/C7", "=Segmentos!G17/1000/D7", "=Segmentos!C57/1000/E7", "=Segmentos!C95/1000/F7", "=Segmentos!D95/1000/G7", "=Segmentos!F95*2/1000/H7"], "nota de segmentos"),
        (13, "Provisao de produtos descontinuados", "USD mi", [0, 0, 0, 0, "=12.332/G7", 0], "DFP 2025 nota 12; add-back so no EBITDA de 2025"),
        (14, "EBITDA reconstruido", "USD mi", ["=Segmentos!F13/1000/C7", "=Segmentos!G13/1000/D7", "=E9-E10-E12+E11", "=F9-F10-F12+F11", "=G9-G10-G12+G11+G13", "=H9-H10-H12+H11"], "2021-22 divulgado; 2023-26 [est] limited"),
        (15, "Margem EBITDA", "%", ["=C14/C8", "=D14/D8", "=E14/E8", "=F14/F8", "=G14/G8", "=H14/H8"], "2025 sem a provisao; 2026E = ritmo do 1S26"),
        (16, "Ativo total", "USD mi", ["=Diagnostico_Advent!B80/1000/C7", "=Diagnostico_Advent!C80/1000/D7", "=Diagnostico_Advent!D80/1000/E7", "=Diagnostico_Advent!E80/1000/F7", "=Diagnostico_Advent!F80/1000/G7", ""], "nota de investimentos"),
    ]
    for row, label, unit, vals, src in hist:
        put(f"A{row}", label); put(f"B{row}", unit, italic=True); put(f"I{row}", src, italic=True)
        for c, v in zip("CDEFGH", vals):
            if v != "":
                is_f = isinstance(v, str) and v.startswith("=")
                put(f"{c}{row}", v, fmt=P1 if unit == "%" else N1, fill=None if is_f else AZUL, note=None if is_f else src)
    put("A18", "Checagem: EBITDA ajustado 2025 em R$ mi"); put("C18", "=G14*G7", fmt=N1, bold=True, fill=VERDE)
    put("I18", "deve dar -6,1 (DFP 2025)", italic=True)

    # 2. Premissas (21-37).
    sec("A21", "2. Premissas do caso-base")
    for c, h in zip("ACDE", ["Premissa", "Valor", "Status", "Fonte / formula"]):
        put(f"{c}22", h, bold=True, fill=CINZA)
    prem = [
        (23, "Cambio de traducao", FX_CLOSE_2025, "R$/USD", "fato", "DFP 2025, fechamento"),
        (24, "Crescimento nominal sem decisao", NOMINAL_GROWTH, "%", "[est]", "perpetuidade do teste de impairment da Tigre USA"),
        (25, "WACC nominal em USD", WACC_USD, "%", "limited", "DFP 2025 nota 13, p.75; WACC do impairment, nao reconstruido"),
        (26, "Imposto combinado", TAX_RATE, "%", "[est]", "21% federal + 4% estadual"),
        (27, "Margem de contribuicao incremental", "=41.8%-Custo_natureza!F33", "%", "proxy", "margem bruta 2025 menos despesa variavel de venda"),
        (28, "Capital de giro da receita nova", NWC_RATIO, "%", "proxy", "modelo Brasil; substituir por PMR, PME e PMP da Tigre USA"),
        (29, "PME para estimar o estoque", "=Margem_caixa!F284", "dias", "proxy", "Tigre consolidada 2025"),
        (30, "COGS sobre receita USA", "=-Segmentos!G8/Segmentos!G7", "%", "fato 2022", "ultimo ano com DRE do segmento"),
        (31, "Cost pool de logistica e planejamento", "=Custo_natureza!F37", "% receita", "proxy", "logistica + veiculos, consolidado 2025"),
        (32, "Carrying cost do estoque reduzido", CARRYING_COST, "%", "benchmark", "APQC mediana"),
        (33, "Custo unico sobre o ganho de um ano", 1.0, "x", "[est]", "base do analista; downside 2,36 vezes (Myers)"),
        (34, "Custo de transicao do estoque", INVENTORY_TRANSITION_RATIO, "% liberacao", "[est]", "transferencia, armazenagem e ruptura"),
        (35, "Margem EBITDA de chegada sem decisao (ritmo do 1S26)", "=(H14*$C$23-(2*Segmentos!F67/1000-$C$38*$C$23)*$C$27)/($C$38*$C$23)", "%", "[est]", "EBITDA do 1S26 realizado + 2S26 = 1S26 menos a receita a menos do 2S x contribuicao; alcancada em 2030, em linha reta desde 2026"),
        (36, "D&A sobre receita (negativa)", "=Segmentos!F81/Segmentos!F67", "%", "fato 6M26", "somada ao EBITDA para chegar ao EBIT"),
        (37, "Estoque elegivel", "=$C$38*$C$30*$C$29/365", "USD mi", "[est]", "receita 2026 x COGS 2022 x PME 2025"),
        (38, "Receita 2026 sem decisao", "=Segmentos!D67*Segmentos!F67/Segmentos!E67/1000/$C$23", "USD mi", "[est]", "2025 x (1S26 / 1S25): corrige a sazonalidade do semestre"),
        (39, "Custo fixo de 2025 mantido em 2026", "=G8*$C$27-G14", "USD mi", "[est]", "receita 2025 x contribuicao menos EBITDA ajustado de 2025 (F51): a piora de 2026 sem decisao"),
    ]
    for row, label, v, unit, st, src in prem:
        is_f = isinstance(v, str) and v.startswith("=")
        put(f"A{row}", label); put(f"B{row}", unit, italic=True)
        put(f"C{row}", v, fmt=P1 if "%" in unit else "0.00x" if unit == "x" else N1, fill=None if is_f else AZUL, note=src)
        put(f"D{row}", st, fill=AMARELO if st in {"[est]", "limited", "proxy"} else None); put(f"E{row}", src, italic=True)

    # 3. Proxy da venda cruzada (40-53).
    sec("A40", "3. Proxy da venda cruzada: RWC comprando a EZ-FLO, hidraulica nos EUA, marcas mantidas")
    rwc = [
        (41, "Preco pago pela EZ-FLO", RWC_PRICE, "USD mi", "RWC, apresentacao da aquisicao (ago/2021), p.5"),
        (42, "EBITDA ajustado da EZ-FLO LTM jul/21", EZFLO_EBITDA_LTM, "USD mi", "idem, p.22 (12,0 vezes o EBITDA sem sinergias, p.5)"),
        (43, "Multiplo com sinergias de receita e custo no ano 3", RWC_MULT_SYNERGY, "x", "idem, p.5"),
        (44, "Sinergia de custo no ano 3", RWC_COST_SYNERGY, "USD mi", "idem, p.24"),
        (45, "EBITDA da sinergia de receita no ano 3", "=C41/C43-C42-C44", "USD mi", "conta: preco / 7,0 menos EBITDA atual menos custo"),
        (46, "Vendas Americas RWC FY2022", RWC_AMERICAS_FY22, "USD mi", "RWC, relatorio anual FY2022, carta do chairman"),
        (47, "Vendas da EZ-FLO dentro do FY2022", EZFLO_IN_FY22, "USD mi", "idem, p.27 (meados de nov a jun)"),
        (48, "Receita da EZ-FLO LTM jul/21", EZFLO_REVENUE_LTM, "USD mi", "apresentacao, p.22"),
        (49, "Receita combinada pro forma", "=C46-C47+C48", "USD mi", "Americas sem EZ-FLO + EZ-FLO ano cheio"),
        (50, "EBITDA de venda cruzada sobre receita combinada", "=C45/C49", "%", "proxy bruta; inclui crescimento esperado, nao realizado"),
        (51, "Captura aplicada", BASE.cross_sell_capture, "%", "ate 90% do benchmark (autor, 20/10/2026)"),
        (52, "EBITDA de venda cruzada aplicado", "=C50*C51", "% receita", "premissa do caso-base [est]"),
        (53, "Receita de venda cruzada", "=C52/C27", "% receita", "EBITDA / margem de contribuicao"),
    ]
    for row, label, v, unit, src in rwc:
        is_f = isinstance(v, str) and v.startswith("=")
        put(f"A{row}", label, bold=row in {50, 52}); put(f"B{row}", unit, italic=True)
        put(f"C{row}", v, fmt=P1 if "%" in unit else "0.0x" if unit == "x" else N1, fill=None if is_f else AZUL, note=None if is_f else src)
        put(f"E{row}", src, italic=True)

    # 4. Calibracao (56-63).
    sec("A56", "4. Calibracao dos benchmarks por decisao")
    for c, h in zip("ABCDEFGI", ["Alavanca", "Decisao", "Piso", "Teto", "Base aplicada", "Captura", "Metrica", "Fonte / regra"]):
        put(f"{c}57", h, bold=True, fill=CINZA)
    cal = [
        (58, "Complexidade total", "1 Portfolio", 0.02, 0.07, BASE.complexity_pp, 0.90, "p.p. de COGS na receita", "BCG 2014 (C32); piso nao fecha o lucro"),
        (59, "Especializacao (dentro da complexidade)", "1 Portfolio", 0.006, 0.006, 0.00486, 0.81, "margem", "L.E.K. (C31); componente, nao aditivo"),
        (60, "Receita recuperada por servico", "2 Entrega", 0.02, 0.04, BASE.recovered_revenue_pct, 0.90, "% receita", "BCG 2023 (C33)"),
        (61, "Estoque elegivel", "2 Entrega", 0.15, 0.30, BASE.inventory_reduction_pct, 0.90, "% estoque", "BCG 2023 (C33); Ingredion -16%"),
        (62, "Logistica e planejamento", "2 Entrega", 0.02, 0.03, BASE.logistics_saving_pct, 0.90, "% cost pool", "BCG 2023 (C33)"),
        (63, "Venda cruzada (EBITDA)", "3 Venda cruzada", "=C50", "=C50", "=C52", "=C51", "% receita", "RWC e EZ-FLO, secao 3"),
    ]
    for row, label, dec, lo, hi, ap, cap, met, src in cal:
        put(f"A{row}", label); put(f"B{row}", dec)
        put(f"C{row}", lo, fmt=P1); put(f"D{row}", hi, fmt=P1)
        put(f"E{row}", ap, fmt=P1, fill=None if isinstance(ap, str) else AZUL, note=None if isinstance(ap, str) else src)
        put(f"F{row}", cap, fmt=P1); put(f"G{row}", met, italic=True); put(f"I{row}", src, italic=True)

    # 5. Projecao (66-108).
    sec("A66", "5. Projecao sem decisao e com as tres decisoes")
    for c, y in zip(YC, YEARS):
        put(f"{c}67", y, bold=True, fill=CINZA)
    put("K67", "2026-33", bold=True, fill=CINZA); put("L67", "Conta", bold=True, fill=CINZA)
    labels = {
        68: "Receita sem decisao", 69: "EBITDA sem decisao", 70: "D&A", 71: "EBIT sem decisao", 72: "Resultado financeiro",
        73: "Lucro antes do imposto sem decisao", 74: "Imposto sem decisao", 75: "Lucro liquido sem decisao",
        77: "Rampa de portfolio e entrega", 78: "Rampa da venda cruzada",
        79: "Receita recuperada por servico", 80: "Receita de venda cruzada", 81: "Receita com as decisoes",
        82: "EBITDA especializacao industrial", 83: "EBITDA complexidade e SKU", 84: "EBITDA S&OP e servico",
        85: "Carrying cost evitado", 86: "Economia de logistica e planejamento", 87: "EBITDA venda cruzada",
        88: "Decisao 1 · Portfolio e fabricas", 89: "Decisao 2 · Entrega no prazo", 90: "Decisao 3 · Venda cruzada",
        91: "EBITDA incremental recorrente", 92: "Custo unico", 93: "EBITDA recorrente com decisoes", 94: "Margem EBITDA sem decisao",
        95: "Margem EBITDA com decisoes", 96: "EBIT recorrente", 97: "Lucro antes do imposto recorrente", 98: "Imposto recorrente",
        99: "Lucro liquido recorrente", 100: "Lucro antes do imposto reportado", 101: "Imposto reportado", 102: "Lucro liquido reportado",
        103: "Capital de giro da receita nova", 104: "Liberacao de estoque", 105: "FCFF incremental", 106: "FCFF incremental acumulado",
        107: "FCFF incremental a valor presente", 108: "Gap de lucro liquido para zero",
    }
    pct_rows, bold_rows = {77, 78, 94, 95}, {75, 81, 88, 89, 90, 91, 93, 99, 102, 105}
    for row, lab in labels.items():
        put(f"A{row}", lab, bold=row in bold_rows); put(f"B{row}", "%" if row in pct_rows else "USD mi", italic=True)
        if row not in pct_rows:
            put(f"K{row}", f"=SUM(C{row}:J{row})", fmt=N1, bold=row in bold_rows)
    proj = base["projection"]
    for i, c in enumerate(YC):
        p = YC[i - 1] if i else None
        put(f"{c}68", "=$C$38" if i == 0 else f"={p}68*(1+$C$24)", fmt=N1)
        put(f"{c}69", f"={c}68*{c}94", fmt=N1); put(f"{c}70", f"={c}68*$C$36", fmt=N1); put(f"{c}71", f"={c}69+{c}70", fmt=N1)
        put(f"{c}72", {0: "=-17.356*2/$C$23", 1: "=-(36*5.49%+42.55*5.99%)", 2: "=-(36*5.49%+42.55*5.99%)", 3: "=-42.55*5.99%", 4: "=-42.55*5.99%"}.get(i, "=0"),
            fmt=N1, note="Term Loan A US$ 36 mi a 5,49% ate 2028 e B US$ 42,55 mi a 5,99% ate 2030 (DFP 2025)" if i == 0 else None)
        put(f"{c}73", f"={c}71+{c}72", fmt=N1); put(f"{c}74", f"=-MAX(0,{c}73*$C$26)", fmt=N1); put(f"{c}75", f"={c}73+{c}74", fmt=N1)
        put(f"{c}77", RAMP[i], fmt=P1, fill=AZUL); put(f"{c}78", CROSS_RAMP[i], fmt=P1, fill=AZUL,
                                                       note="comeca depois do gate de servico (mes 18) e leva tres anos, como na RWC" if i == 0 else None)
        put(f"{c}79", f"={c}68*$E$60*{c}77", fmt=N1); put(f"{c}80", f"={c}68*$C$53*{c}78", fmt=N1)
        put(f"{c}81", f"={c}68+{c}79+{c}80", fmt=N1)
        put(f"{c}82", f"={c}68*$E$59*{c}77", fmt=N1); put(f"{c}83", f"={c}68*($E$58-$E$59)*{c}77", fmt=N1)
        put(f"{c}84", f"={c}79*$C$27", fmt=N1); put(f"{c}85", f"=$C$37*$E$61*$C$32*(1+$C$24)^{i}*{c}77", fmt=N1)
        put(f"{c}86", f"={c}68*$C$31*$E$62*{c}77", fmt=N1); put(f"{c}87", f"={c}68*$C$52*{c}78", fmt=N1)
        put(f"{c}88", f"={c}82+{c}83", fmt=N1); put(f"{c}89", f"={c}84+{c}85+{c}86", fmt=N1); put(f"{c}90", f"={c}87", fmt=N1)
        put(f"{c}91", f"=SUM({c}82:{c}87)", fmt=N1)
        put(f"{c}92", -proj[i]["one_off_cost_usdm"], fmt=N1, fill=AZUL,
            note="custo unico = ganho de um ano de cada alavanca; portfolio e entrega 60% em 2026 e 40% em 2027, venda cruzada 50% em 2027 e 50% em 2028" if i == 0 else None)
        m94 = ("=($C$68*$C$27-$C$39)/$C$68" if i == 0 else
               f"=$C$94+($C$35-$C$94)*MIN({i},{RECOVERY_YEARS})/{RECOVERY_YEARS}")
        put(f"{c}93", f"={c}69+{c}91", fmt=N1); put(f"{c}94", m94, fmt=P1,
            note="F51: 2026 = custo fixo de 2025 sobre a receita de 2026; sobe em linha reta ate o ritmo do 1S26 (C35) em 2030" if i == 0 else None)
        put(f"{c}95", f"={c}93/{c}81", fmt=P1)
        put(f"{c}96", f"={c}93+{c}70", fmt=N1); put(f"{c}97", f"={c}96+{c}72", fmt=N1); put(f"{c}98", f"=-MAX(0,{c}97*$C$26)", fmt=N1)
        put(f"{c}99", f"={c}97+{c}98", fmt=N1); put(f"{c}100", f"={c}97+{c}92", fmt=N1); put(f"{c}101", f"=-MAX(0,{c}100*$C$26)", fmt=N1)
        put(f"{c}102", f"={c}100+{c}101", fmt=N1)
        put(f"{c}103", f"=-(({c}79+{c}80)-{('0' if i == 0 else f'({p}79+{p}80)')})*$C$28", fmt=N1)
        rel = INVENTORY_CUM_RAMP[i] - (INVENTORY_CUM_RAMP[i - 1] if i else 0.0)
        put(f"{c}104", f"=$C$37*$E$61*{rel}", fmt=N1)
        put(f"{c}105", f"={c}91*(1-$C$26)+{c}92+{c}103+{c}104", fmt=N1)
        put(f"{c}106", f"=SUM($C$105:{c}105)", fmt=N1); put(f"{c}107", f"={c}105/(1+$C$25)^({c}$67-2025)", fmt=N1)
        put(f"{c}108", f"=MAX(-{c}99,0)", fmt=N1)
    put("L80", "receita = EBITDA da proxy / contribuicao", italic=True)
    put("L99", "regra: negativo cai todo ano, fica positivo e cresce depois", italic=True)

    # 6. Retorno por alavanca e por decisao (111-127).
    sec("A111", "6. Retorno isolado por alavanca e por decisao [FCFF USD mi]")
    for c, y in zip(YC, YEARS):
        put(f"{c}112", y, bold=True, fill=CINZA)
    for c, h in zip("KLM", ["VPL", "TIR", "Payback"]):
        put(f"{c}112", h, bold=True, fill=CINZA)
    for row, lv in enumerate(base["lever_returns"], start=113):
        put(f"A{row}", lv["lever_label"])
        for c, y in zip(YC, YEARS):
            put(f"{c}{row}", lv["fcff_by_year"][y], fmt=N1)
        put(f"K{row}", f"=NPV($C$25,C{row}:J{row})", fmt=N1)
        put(f"L{row}", f"=IRR(C{row}:J{row})" if lv["irr"] is not None else "n.m.", fmt=P1)
        put(f"M{row}", lv["payback_year"] or "nao paga")
    drows = {"portfolio": (120, "113:114"), "entrega": (121, "115:117"), "cross_sell": (122, "118:118")}
    for d in base["decisions"]:
        row, rng = drows[d["decision"]]
        a, b = rng.split(":")
        put(f"A{row}", f"Decisao · {d['label']}", bold=True)
        for c in YC:
            put(f"{c}{row}", f"=SUM({c}{a}:{c}{b})", fmt=N1, bold=True)
        put(f"K{row}", f"=NPV($C$25,C{row}:J{row})", fmt=N1, bold=True)
        put(f"L{row}", f"=IRR(C{row}:J{row})" if d["irr"] is not None else "n.m.", fmt=P1)
        put(f"M{row}", d["payback_year"] or "nao paga")
    put("A124", "Pacote", bold=True)
    for c in YC:
        put(f"{c}124", f"=SUM({c}120:{c}122)", fmt=N1, bold=True)
    put("K124", "=NPV($C$25,C124:J124)", fmt=N1, bold=True, fill=VERDE); put("L124", "=IRR(C124:J124)", fmt=P1, bold=True, fill=VERDE)
    put("M124", base["payback_year"], bold=True, fill=VERDE)

    # 7. Decisoes no ano cheio (127-132).
    sec("A127", f"7. As tres decisoes no ano cheio ({FULL_YEAR}) [USD mi]")
    for c, h in zip("BCDEFGH", ["Receita", "EBITDA", "Lucro", "Custo unico", "Estoque liberado", "VPL", "Payback"]):
        put(f"{c}128", h, bold=True, fill=CINZA)
    fy = YC[YEARS.index(FULL_YEAR)]
    dmap = {"portfolio": (129, "0", f"={fy}88", "113:114"), "entrega": (130, f"={fy}79", f"={fy}89", "115:117"),
            "cross_sell": (131, f"={fy}80", f"={fy}90", "118:118")}
    for d in base["decisions"]:
        row, rev_f, eb_f, rng = dmap[d["decision"]]
        put(f"A{row}", d["label"], bold=True)
        put(f"B{row}", rev_f if rev_f.startswith("=") else 0.0, fmt=N1); put(f"C{row}", eb_f, fmt=N1); put(f"D{row}", f"=C{row}*(1-$C$26)", fmt=N1)
        put(f"E{row}", d["one_off_cost_usdm"], fmt=N1); put(f"F{row}", d["inventory_release_usdm"], fmt=N1)
        put(f"G{row}", f"=K{drows[d['decision']][0]}", fmt=N1); put(f"H{row}", d["payback_year"] or "nao paga")
    put("A132", "Total", bold=True)
    for c in "BCDEFG":
        put(f"{c}132", f"=SUM({c}129:{c}131)", fmt=N1, bold=True)

    # 8. Sintese (135-147).
    sec("A135", "8. Sintese e testes da restricao de lucro")
    syn = [
        (136, "Ano de breakeven do lucro recorrente", base["breakeven_year"], None, "primeiro ano de lucro recorrente"),
        (137, "VPL do pacote", "=K124", N1, "USD mi, sem perpetuidade"),
        (138, "VPL traduzido", "=C137*$C$23", N1, "R$ mi, cambio de fechamento 2025"),
        (139, "TIR do projeto operacional", "=L124", P1, "investimento pequeno; usar o VPL"),
        (140, "Payback nominal", base["payback_year"], None, "ano"),
        (141, "EBITDA incremental acumulado", "=K91", N1, "USD mi"),
        (142, "FCFF incremental acumulado", "=K105", N1, "USD mi"),
        (143, "Lucro recorrente acumulado", "=K99", N1, "USD mi"),
        (144, "Lucro cresce todo ano", '=IF(AND(D99>C99,E99>D99,F99>E99,G99>F99,H99>G99,I99>H99,J99>I99),"CONFERE","DIVERGE")', None, "2026-2033"),
        (145, f"Complexidade minima para lucro em {be}", min_complexity_for_profit(BASE, be), P1, "p.p. da receita, demais decisoes no base"),
        (146, f"Lucro com decisao menos sem decisao em {be}", f"={bc}99-{bc}75", N1, "o que as decisoes somam ao lucro no ano do breakeven"),
        (147, "Capex evitado no base", 0.0, N1, "zero; capacidade liberada nao monetizada"),
        (148, "Complexidade minima para lucro em 2031 (sem juros)", min_complexity_for_profit(BASE, 2031), P1, "p.p. da receita; o lucro sustentavel"),
    ]
    for row, lab, v, fmt, nota in syn:
        put(f"A{row}", lab); put(f"C{row}", v, fmt=fmt, bold=True, fill=VERDE if row in {136, 137, 138, 140, 144, 148} else None)
        put(f"E{row}", nota, italic=True)

    # 9. Cenarios (150-156).
    sec("A150", "9. Cenarios de captura")
    for c, h in zip("ABCDEFGH", ["Cenario", "Complexidade", "Receita recuperada", "Estoque", "Venda cruzada", "VPL USD mi", "Lucro positivo", "Nota"]):
        put(f"{c}151", h, bold=True, fill=CINZA)
    for row, key in enumerate(["downside_25_teto", "conservador_90_piso", "50_teto", "base_90_teto", "100_teto"], start=152):
        s, r = SCENARIOS[key], scen[key]
        put(f"A{row}", s.name, bold=key == "base_90_teto"); put(f"B{row}", s.complexity_pp, fmt=P1); put(f"C{row}", s.recovered_revenue_pct, fmt=P1)
        put(f"D{row}", s.inventory_reduction_pct, fmt=P1); put(f"E{row}", s.cross_sell_capture, fmt=P1); put(f"F{row}", r["npv_usdm"], fmt=N1)
        put(f"G{row}", r["breakeven_year"] or "nao chega"); put(f"H{row}", s.note, italic=True)

    # 10. Heatmap do pacote (159-165) e 11. venda cruzada x servico (168-174).
    def heat(start: int, title: str, kind: str, rlab: str, clab: str) -> None:
        sec(f"A{start}", title)
        items = [x for x in sens if x["sensitivity"] == kind]
        cols = sorted({x["column_input"] for x in items}); rows = sorted({x["row_input"] for x in items})
        put(f"B{start + 1}", f"{rlab} \\ {clab}", italic=True)
        for c, v in zip("CDEFG", cols):
            put(f"{c}{start + 1}", v, fmt=P1, bold=True, fill=CINZA)
        for ri, rv in enumerate(rows, start=start + 2):
            put(f"B{ri}", rv, fmt=P1, bold=True)
            for c, cv in zip("CDEFG", cols):
                put(f"{c}{ri}", next(x for x in items if x["row_input"] == rv and x["column_input"] == cv)["npv_usdm"], fmt=N1)
    heat(159, "10. VPL do pacote: ganho de margem do portfolio x receita perdida na cauda [USD mi]", "package_margin_x_lost_revenue", "margem", "receita perdida")
    heat(168, "11. VPL do pacote: captura da venda cruzada x receita recuperada por servico [USD mi]", "cross_sell_x_service", "venda cruzada", "servico")

    # 12. Tornado (176-186).
    sec("A176", "12. Tornado do VPL do pacote")
    for c, h in zip("ABCDE", ["Variavel", "Lado", "VPL USD mi", "Delta vs base", "Lucro positivo"]):
        put(f"{c}177", h, bold=True, fill=CINZA)
    for row, x in enumerate([x for x in sens if x["sensitivity"] == "tornado"], start=178):
        put(f"A{row}", x["row_input"]); put(f"B{row}", x["column_input"]); put(f"C{row}", x["npv_usdm"], fmt=N1)
        put(f"D{row}", x["delta_vs_base_usdm"], fmt=N1); put(f"E{row}", x["breakeven_year"] or "nao chega")

    # 13. Checagens (189-197).
    sec("A189", "13. Checagens")
    chk = [
        (190, "EBITDA incremental = soma das decisoes", "=MAX(" + ",".join(f"ABS({c}91-{c}88-{c}89-{c}90)" for c in YC) + ")"),
        (191, "FCFF do modelo = soma das alavancas", "=MAX(" + ",".join(f"ABS({c}105-{c}124)" for c in YC) + ")"),
        (192, "Decisoes no ano cheio = projecao", f"=ABS(C132-{fy}91)"),
        (193, "Prejuizo cai ate o breakeven", '=IF(AND(D99>C99,E99>D99),"CONFERE","DIVERGE")'),
        (194, f"Lucro positivo em {be} e em 2033", f'=IF(AND({bc}99>0,J99>0),"CONFERE","DIVERGE")'),
        (195, "Lucro cresce depois do breakeven", "=C144"),
        (196, "Venda cruzada so depois do gate", '=IF(AND(C78=0,D78=0),"CONFERE","DIVERGE")'),
        (197, "Proxy RWC dentro de 90%", '=IF(C51<=90%,"CONFERE","DIVERGE")'),
    ]
    for row, lab, f in chk:
        put(f"A{row}", lab); put(f"C{row}", f, fmt=N2 if row in {190, 191, 192} else None, bold=True, fill=VERDE)
    return {"aba": "EUA_Operacao", "depois_de": "Internacional", "larguras": {"A": 46, "B": 16, "C:J": 13, "K:M": 15},
            "ultima_linha": 197, "indice": {"D": "=EUA_Operacao!C190+EUA_Operacao!C191+EUA_Operacao!C192"}, "ops": ops}


def build_e5(base: dict[str, Any], sens: list[dict[str, Any]]) -> dict[str, Any]:
    ops: list[dict[str, Any]] = []
    e = lambda a, v, **k: ops.append(op(a, v, **k))
    t = lambda a, txt: e(a, txt, bold=True)
    src = lambda a, txt: e(a, txt, italic=True)
    e("A552", "F50 · Tese 2 EUA — dados dos slides 17 a 20 (F50c)", bold=True, fill=NAVY, color=BRANCO)
    src("A553", "Tudo ligado a EUA_Operacao; projecoes [est] em USD mi nominais (slide 19 em R$ pelo cambio de fechamento de 2025); sem perpetuidade")

    # Slide 17: marcos e receita em dolar.
    t("A555", "Slide 17 — marcos da Tigre USA")
    for c, h in zip("ABC", ["Ano", "Marco", "Numero"]):
        e(f"{c}556", h, bold=True, fill=CINZA)
    marcos = [
        (557, 2006, "Tigre entra nos EUA com Janesville, conexoes PVC e ABS", None, "registro estadual e site da Tigre USA (plantas_tigre_eua.csv)"),
        (558, 2021, "Compra da Dura, com Beaumont e Celina [R$ mi]", 435.226, "DFP 2021, nota de combinacao de negocios"),
        (559, 2022, "Pico de receita [R$ mi]", "=Segmentos!G7/1000", "DFP 2022, nota de segmentos"),
        (560, 2024, "Primeiro prejuizo [R$ mi]", "=Diagnostico_Advent!E90/1000", "DFP 2024, nota de investimentos"),
        (561, 2025, "Prejuizo com EBITDA perto de zero [R$ mi]", "=Diagnostico_Advent!F90/1000", "DFP 2025"),
        (562, 2025, "Divida em dois term loans [US$ mi]", 78.55, "DFP 2025: US$ 36 mi a 5,49% e US$ 42,55 mi a 5,99%"),
        (563, 2026, "Receita do 1S26 [R$ mi]", "=Segmentos!F67/1000", "ITR 2T26"),
    ]
    for row, y, txt, v, s_ in marcos:
        e(f"A{row}", y); e(f"B{row}", txt)
        if v is not None:
            e(f"C{row}", v, fmt=N1, fill=None if isinstance(v, str) else AZUL, note=None if isinstance(v, str) else s_)
        src(f"D{row}", s_)
    t("A565", "Slide 17 — receita e lucro da Tigre USA em dolar [USD mi]")
    for c, y in zip("BCDEF", [2021, 2022, 2023, 2024, 2025]):
        e(f"{c}566", y, bold=True, fill=CINZA)
    e("A567", "Receita"); e("A568", "Lucro liquido")
    for c, s_ in zip("BCDEF", "CDEFG"):
        e(f"{c}567", f"=EUA_Operacao!{s_}8", fmt=N1); e(f"{c}568", f"=EUA_Operacao!{s_}9", fmt=N1)
    src("A569", "Fonte: Tigre DFP 2021-2025, segmentos e investimentos, pela PTAX media")

    # Slide 18: obras e juro; EBITDA da Tigre e dos pares (2022 = 100).
    t("A571", "Slide 18 — obras iniciadas e juro hipotecario de 30 anos nos EUA (media anual)")
    hs = {2020: 1394.0, 2021: 1603.0, 2022: 1550.25, 2023: 1420.9166666666667, 2024: 1370.0, 2025: 1355.8333333333333}
    ju = {2020: 3.11, 2021: 2.96, 2022: 5.33, 2023: 6.80, 2024: 6.72, 2025: 6.60}
    for c, y in zip("BCDEFG", hs):
        e(f"{c}572", y, bold=True, fill=CINZA)
    e("A573", "Obras iniciadas [mil unidades por ano]"); e("A574", "Juro de 30 anos [%]")
    for c, y in zip("BCDEFG", hs):
        e(f"{c}573", hs[y], fmt="#,##0", fill=AZUL, note="US Census HOUST via FRED, media dos 12 meses SAAR; housing_juros_mensal.csv" if y == 2020 else None)
        e(f"{c}574", ju[y], fmt="0.0", fill=AZUL, note="Freddie Mac MORTGAGE30US via FRED, media do ano; housing_juros_mensal.csv" if y == 2020 else None)
    src("A575", "Fonte: US Census (HOUST) e Freddie Mac (MORTGAGE30US), via FRED; teses_finais/EUA/dados/housing_juros_mensal.csv")
    t("A577", "Slide 18 — EBITDA da Tigre USA e dos pares [USD mi e indice 2022 = 100]")
    for c, y in zip("BCDE", [2022, 2023, 2024, 2025]):
        e(f"{c}578", y, bold=True, fill=CINZA)
    e("A579", "Tigre USA [USD mi]")
    for c, s_ in zip("BCDE", "DEFG"):
        e(f"{c}579", f"=EUA_Operacao!{s_}14", fmt=N1)
    wlk = [955.0, 949.0, 1050.0, 823.0]
    ads_ebit = [719.310, 732.131, 657.436, 619.202]
    ads_da = [145.149, 154.903, 183.281, 216.261]
    e("A580", "Westlake HIP, EBITDA do segmento [USD mi]")
    e("A581", "ADS, lucro operacional + D&A, ano fiscal ate marco seguinte [USD mi]")
    for k, c in enumerate("BCDE"):
        e(f"{c}580", wlk[k], fmt=N1, fill=AZUL, note=("Westlake, release do 4T (8-K Ex. 99.1, SEC): 2022 e 2023 no release de fev/2024; 2024 e 2025 no de fev/2026; "
                                                        "2025 como reportado, com US$ 16 mi de reestruturacao") if k == 0 else None)
        e(f"{c}581", f"={ads_ebit[k]}+{ads_da[k]}", fmt=N1, fill=AZUL,
          note="ADS 10-K via SEC XBRL (peers_sec_xbrl.csv): OperatingIncomeLoss + DepreciationAndAmortization; 2022 = FY mar/23" if k == 0 else None)
    e("A582", "Tigre USA [indice]"); e("A583", "Westlake HIP [indice]"); e("A584", "ADS [indice]")
    for c in "BCDE":
        for r_ix, r_src in ((582, 579), (583, 580), (584, 581)):
            e(f"{c}{r_ix}", f"={c}{r_src}/$B{r_src}*100", fmt=N1)
    src("A585", "Fonte: Tigre (DFP, EBITDA 2023-25 reconstruido, limited); Westlake (releases do 4T, SEC); ADS (10-K, SEC); base 2022 = primeiro ano cheio com a Dura")

    # Slide 19: quatro alavancas em R$ (cascata do EBITDA de 2025 ao ano cheio).
    t("A587", f"Slide 19 — EBITDA da Tigre USA apos as alavancas [R$ mi, ano cheio {FULL_YEAR}]")
    fy = YC[YEARS.index(FULL_YEAR)]
    fx = "EUA_Operacao!$C$23"
    casc = [
        (588, "EBITDA ajustado de 2025", "=EUA_Operacao!G14*EUA_Operacao!G7"),
        (589, "Recuperacao sem decisao (ritmo do 1S26 e crescimento)", f"=EUA_Operacao!{fy}69*{fx}-B588"),
        (590, "1 Portfolio reduzido", f"=EUA_Operacao!{fy}88*{fx}"),
        (591, "2 Producao no prazo", f"=EUA_Operacao!{fy}84*{fx}"),
        (592, "3 Menos estoque", f"=(EUA_Operacao!{fy}85+EUA_Operacao!{fy}86)*{fx}"),
        (593, "4 Venda cruzada", f"=EUA_Operacao!{fy}90*{fx}"),
        (594, f"EBITDA {FULL_YEAR} com as alavancas", f"=EUA_Operacao!{fy}93*{fx}"),
        (595, "Margem EBITDA sem decisao", f"=EUA_Operacao!{fy}94"),
        (596, "Margem EBITDA com as alavancas", f"=EUA_Operacao!{fy}95"),
        (597, "Estoque liberado, uma vez [R$ mi]", f"=EUA_Operacao!F130*{fx}"),
        (598, "Checagem da cascata", "=B594-SUM(B588:B593)"),
    ]
    for row, lab, f in casc:
        e(f"A{row}", lab, bold=row in {588, 594}); e(f"B{row}", f, fmt=P1 if row in {595, 596} else N1, fill=VERDE if row == 598 else None)
    src("A599", "Fonte: EUA_Operacao secoes 5 e 7 [est]; 2025 pela PTAX media e projecao pelo cambio de fechamento de 2025 (a diferenca de cambio fica na recuperacao)")

    # Slide 20: EBITDA, lucro, caixa e sensibilidade.
    t("A601", "Slide 20 — EBITDA, lucro e caixa sem e com as decisoes [USD mi]")
    for c, y in zip("BCDEFGHI", YEARS):
        e(f"{c}602", y, bold=True, fill=CINZA)
    rows20 = [(603, "EBITDA sem decisao", "=EUA_Operacao!{c}69", N1), (604, "EBITDA com as decisoes", "=EUA_Operacao!{c}93", N1),
              (605, "Margem EBITDA sem decisao", "=EUA_Operacao!{c}94", P1), (606, "Margem EBITDA com as decisoes", "=EUA_Operacao!{c}95", P1),
              (607, "Lucro liquido sem decisao", "=EUA_Operacao!{c}75", N1), (608, "Lucro liquido com as decisoes", "=EUA_Operacao!{c}99", N1),
              (609, "Margem liquida sem decisao", "=EUA_Operacao!{c}75/EUA_Operacao!{c}68", P1),
              (610, "Margem liquida com as decisoes", "=EUA_Operacao!{c}99/EUA_Operacao!{c}81", P1),
              (611, "FCFF incremental", "=EUA_Operacao!{c}105", N1), (612, "FCFF incremental acumulado", "=EUA_Operacao!{c}106", N1)]
    for row, lab, f, fmt in rows20:
        e(f"A{row}", lab, bold=row in {604, 608, 611})
        for c, s_ in zip("BCDEFGHI", YC):
            e(f"{c}{row}", f.format(c=s_), fmt=fmt)
    e("A613", "VPL [USD mi]"); e("B613", "=EUA_Operacao!C137", fmt=N1, bold=True)
    e("A614", "VPL [R$ mi]"); e("B614", "=EUA_Operacao!C138", fmt=N1, bold=True)
    e("A615", "TIR"); e("B615", "=EUA_Operacao!C139", fmt=P1)
    e("A616", "Payback"); e("B616", "=EUA_Operacao!C140")
    e("A617", "Breakeven do lucro"); e("B617", "=EUA_Operacao!C136")
    e("A618", f"Margem minima do portfolio para lucro em {base['breakeven_year']}"); e("B618", "=EUA_Operacao!C145", fmt=P1)
    e("A619", "Custo unico total [USD mi]"); e("B619", "=EUA_Operacao!E132", fmt=N1)
    e("A630", "Margem minima do portfolio para lucro em 2031"); e("B630", "=EUA_Operacao!C148", fmt=P1)
    src("A620", "Fonte: modelo F50 [est]; WACC USD de 10,5% da DFP 2025; sem perpetuidade")
    t("A622", "Slide 20 — VPL do pacote por ganho de margem do portfolio e receita perdida na cauda [USD mi]")
    for c, s_ in zip("BCDEF", "CDEFG"):
        e(f"{c}623", f"=EUA_Operacao!{s_}160", fmt=P1, bold=True, fill=CINZA)
    for row, srow in zip(range(624, 629), range(161, 166)):
        e(f"A{row}", f"=EUA_Operacao!B{srow}", fmt=P1, bold=True)
        for c, s_ in zip("BCDEF", "CDEFG"):
            e(f"{c}{row}", f"=EUA_Operacao!{s_}{srow}", fmt=N1)
    src("A629", "Fonte: EUA_Operacao secao 10 [est]")
    t("A631", "Slide 19 — cascata em colunas empilhadas [R$ mi]: seis colunas, a do meio cruza o zero")
    for c, h in zip("ABCDEFG", ["Coluna", "Invisivel", "Aumento", "Aumento abaixo de zero", "Reducao", "Total", "Rotulo"]):
        e(f"{c}632", h, bold=True, fill=CINZA)
    wf = [
        (633, "EBITDA 2025", "=0", "=0", "=0", "=0", "=B588", "=B588"),
        (634, "Recuperacao sem decisao", "=0", "=B588+B589", "=B588", "=0", "=0", "=B589"),
        (635, "Portfolio e fabricas", "=B588+B589", "=B590", "=0", "=0", "=0", "=B590"),
        (636, "Entrega no prazo", "=SUM(B588:B590)", "=B591+B592", "=0", "=0", "=0", "=B591+B592"),
        (637, "Venda cruzada", "=SUM(B588:B592)", "=B593", "=0", "=0", "=0", "=B593"),
        (638, f"EBITDA {FULL_YEAR}", "=0", "=0", "=0", "=0", "=B594", "=B594"),
    ]
    for row, lab, *vals in wf:
        e(f"A{row}", lab, bold=row in {633, 638})
        for c, f in zip("BCDEFG", vals):
            e(f"{c}{row}", f, fmt=N1)
    e("A639", "Checagem: topo da ultima escada = total")
    e("B639", "=B637+C637-F638", fmt=N1, fill=VERDE)
    src("A640", "Recuperacao cruza o zero: -6,1 vai em 'Aumento abaixo de zero' (mesma cor do aumento) e 64,0 em 'Aumento'; Reducao fica zerada (nao ha queda)")
    t("A642", "Slide 20 — EBITDA sem decisao e incremental [USD mi]")
    for c, y in zip("BCDEFGHI", YEARS):
        e(f"{c}643", y, bold=True, fill=CINZA)
    for row, lab, srow in [(644, "EBITDA sem decisao", 69), (645, "EBITDA incremental das decisoes", 91), (646, "EBITDA com as decisoes", 93)]:
        e(f"A{row}", lab, bold=row in {644, 646})
        for c, s_ in zip("BCDEFGHI", YC):
            e(f"{c}{row}", f"=EUA_Operacao!{s_}{srow}", fmt=N1)
    src("A647", "Fonte: EUA_Operacao linhas 69, 91 e 93 [est]")
    return {"aba": "E5_Deck", "range_guard": "A552:N700", "limpar": "A552:N700", "ops": ops}


def main() -> None:
    results = {k: calculate(v) for k, v in SCENARIOS.items()}
    base = results["base_90_teto"]
    sens = build_sensitivities(base)
    write_csv(DATA / "projecao_modelo_eua.csv", [rnd(r) for r in base["projection"]])
    write_csv(DATA / "retorno_alavancas_eua.csv", [rnd({**{k: v for k, v in r.items() if k != "fcff_by_year"},
                                                         **{f"fcff_{y}_usdm": r["fcff_by_year"][y] for y in YEARS}}) for r in base["lever_returns"]])
    write_csv(DATA / "retorno_decisoes_eua.csv", [rnd({**{k: v for k, v in r.items() if k != "fcff_by_year"},
                                                        **{f"fcff_{y}_usdm": r["fcff_by_year"][y] for y in YEARS}}) for r in base["decisions"]])
    write_csv(DATA / "sensibilidades_modelo_eua.csv", [rnd(r) for r in sens])
    write_csv(DATA / "premissas_modelo_retorno_eua.csv", [rnd({"scenario_id": k, "scenario": s.name, "complexity_margin": s.complexity_pp,
                                                               "recovered_revenue": s.recovered_revenue_pct, "inventory_reduction": s.inventory_reduction_pct,
                                                               "logistics_saving": s.logistics_saving_pct, "cross_sell_capture": s.cross_sell_capture,
                                                               "one_off_factor": s.one_off_factor, "npv_usdm": results[k]["npv_usdm"],
                                                               "breakeven_year": results[k]["breakeven_year"], "note": s.note}) for k, s in SCENARIOS.items()])
    payload = {"mandate": {"date_base": "2025-12-31", "forecast": "2026-2033", "currency": "USD nominal", "fx": FX_CLOSE_2025, "wacc_usd": WACC_USD,
                           "tax_rate": TAX_RATE, "full_year": FULL_YEAR, "status": "limited",
                           "cross_sell_proxy": {"synergy_ebitda_usdm": CROSS_SELL_SYNERGY_EBITDA, "combined_revenue_usdm": CROSS_SELL_COMBINED_REVENUE,
                                                "ebitda_pct_revenue": CROSS_SELL_PROXY, "capture": BASE.cross_sell_capture}},
               "base_case": rnd(base), "scenarios": rnd(results)}
    (DATA / "modelo_retorno_eua.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "f50_eua_operacao_ops.json").write_text(json.dumps(build_sheet(base, results, sens), ensure_ascii=False), encoding="utf-8")
    (DATA / "f50_e5_deck_ops.json").write_text(json.dumps(build_e5(base, sens), ensure_ascii=False), encoding="utf-8")
    p = base["projection"]
    print(json.dumps({"npv_usdm": round(base["npv_usdm"], 2), "npv_brlm": round(base["npv_brlm"], 1), "irr": round(base["irr"] or 0, 3),
                      "payback": base["payback_year"], "breakeven": base["breakeven_year"], "growth_ok": base["post_breakeven_growth_ok"],
                      "proxy": round(CROSS_SELL_PROXY, 5), "ni": [round(r["recurring_net_income_usdm"], 2) for r in p],
                      "ni_sem": [round(r["baseline_net_income_usdm"], 2) for r in p],
                      "decisions": [(d["label"], round(d["revenue_full_year_usdm"], 2), round(d["ebitda_full_year_usdm"], 2), round(d["npv_usdm"], 2), d["payback_year"]) for d in base["decisions"]],
                      "min_cx": round(min_complexity_for_profit(BASE, base["breakeven_year"]), 4)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
