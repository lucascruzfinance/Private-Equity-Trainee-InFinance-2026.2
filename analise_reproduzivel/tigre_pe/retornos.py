"""Retornos do fundo e da Advent, recalculados a partir das séries do modelo.

Mecânica (a mesma da aba `Deal e Retornos`, convenção anual):
    ano de entrada (2026):  − cheque (R$ 1,6 bi pelos 25%)
    anos seguintes:         + participação × dividendos pagos pela Tigre no ano
    ano de saída:           + participação × (múltiplo de saída × EBITDA − dívida líquida)

O equity de entrada fecha por construção: 25% × (8,4076 × EBITDA 2026E − dívida líquida 2025) = R$ 1.600.000 mil.

Para testar a robustez do retorno usamos um **modelo reduzido linear**: o EBITDA, a dívida e o dividendo de cada ano são os do
caso standalone mais uma fração `x` do incremental de cada tese (linhas 222-226 da aba). Dividendo e dívida
incrementais não vêm abertos por tese no Excel; são rateados pela participação de cada tese no EBITDA incremental do
ano (aproximação declarada). Por construção, x = 0 reproduz o standalone e x = 1 reproduz o caso InFinance,
o que os testes conferem contra o Excel.
"""
from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from .financas import moic, tir, tir_real, tir_vetorizada
from .modelo import TESES, ModeloTigre

Serie = Mapping[int, float]


# --------------------------------------------------------------------------------------------------- fundo (InFinance)
def fluxos_fundo(m: ModeloTigre, ebitda: Serie | None = None, nd: Serie | None = None, div: Serie | None = None,
                 ano_saida: int | None = None, multiplo: float | None = None) -> list[float]:
    """Fluxos anuais do fundo, do ano de entrada ao de saída.

    Args:
        m: modelo carregado.
        ebitda: série de EBITDA (padrão: caso InFinance, com as três teses).
        nd: série de dívida líquida (padrão: caso InFinance).
        div: série de dividendos pagos pela Tigre (padrão: caso InFinance).
        ano_saida: ano da venda (padrão: o do modelo, 2030).
        multiplo: EV/EBITDA de saída (padrão: o do modelo, 8,4076x).

    Returns:
        Lista de fluxos em R$ mil; o índice 0 é o ano de entrada.
    """
    ebitda = ebitda or m.ebitda_if
    nd = nd or m.nd_if
    div = div or m.div_if
    ano_saida = ano_saida or m.ano_saida
    multiplo = m.multiplo_saida if multiplo is None else multiplo
    if ano_saida <= m.ano_entrada:
        raise ValueError("o ano de saída precisa ser posterior ao de entrada")
    fluxos = [-m.cheque]
    for ano in range(m.ano_entrada + 1, ano_saida + 1):
        f = m.participacao * div[ano]
        if ano == ano_saida:
            f += m.participacao * (multiplo * ebitda[ano] - nd[ano])
        fluxos.append(f)
    return fluxos


def retorno(fluxos: list[float]) -> tuple[float, float]:
    """(TIR, MOIC) de uma lista de fluxos."""
    return tir(fluxos), moic(fluxos)


def cascata_por_tese(m: ModeloTigre) -> dict[str, float]:
    """TIR acumulada: standalone, + valor de cada tese na saída, + dividendo incremental líquido da dívida.

    Reproduz `Deal e Retornos!L26:L30`. O valor de uma tese na saída é 25% × múltiplo × EBITDA incremental da
    tese no ano de saída; o último degrau soma os dividendos incrementais e desconta a dívida incremental.
    """
    T = m.ano_saida
    base = fluxos_fundo(m, m.ebitda_sa, m.nd_sa, m.div_sa)
    out = {"Standalone": tir(base)}
    acumulado = list(base)
    for tese in TESES:
        acumulado[-1] += m.participacao * m.multiplo_saida * m.delta_ebitda[tese][T]
        out[tese] = tir(acumulado)
    out["Dividendo incremental"] = tir(fluxos_fundo(m))
    return out


def ponte_por_alavanca(m: ModeloTigre) -> dict[str, float]:
    """Ponte do valor do fundo em R$ mil: entrada → EBITDA → alavancagem → múltiplo → dividendos.

    Reproduz os blocos `Deal e Retornos!G55:P65` (valores) e `L49:L53` (TIR acumulada por alavanca).
    """
    T, k, M = m.ano_saida, m.participacao, m.multiplo_saida
    return {
        "Equity de entrada": m.cheque,
        "Geração de EBITDA": k * M * (m.ebitda_if[T] - m.ebitda_2026),
        "Alavancagem": -k * (m.nd_if[T] - m.divida_liquida_2025),
        "Expansão de múltiplo": k * (M - m.multiplo_entrada) * m.ebitda_if[T],
        "Dividendos": k * sum(m.div_if[a] for a in range(m.ano_entrada + 1, T + 1)),
    }


def tir_por_alavanca(m: ModeloTigre) -> dict[str, float]:
    """TIR acumulada a cada alavanca da ponte (mesma ordem de `ponte_por_alavanca`)."""
    ponte, n = ponte_por_alavanca(m), m.ano_saida - m.ano_entrada
    saida, out = 0.0, {}
    for nome in ("Equity de entrada", "Geração de EBITDA", "Alavancagem", "Expansão de múltiplo"):
        saida += ponte[nome]
        if nome != "Equity de entrada":
            out[nome] = tir([-m.cheque] + [0.0] * (n - 1) + [saida])
    out["Dividendos"] = tir(fluxos_fundo(m))
    return out


def grade_saida(m: ModeloTigre, anos: list[int], multiplos: list[float]) -> tuple[np.ndarray, np.ndarray]:
    """TIR e MOIC do fundo por ano de saída (linhas) × múltiplo de saída (colunas), caso InFinance."""
    t = np.zeros((len(anos), len(multiplos)))
    mo = np.zeros_like(t)
    for i, a in enumerate(anos):
        for j, mult in enumerate(multiplos):
            f = fluxos_fundo(m, ano_saida=a, multiplo=mult)
            t[i, j], mo[i, j] = tir(f), moic(f)
    return t, mo


# ------------------------------------------------------------------------------------------------------------ Advent
def fluxos_advent_aceita(m: ModeloTigre) -> dict[int, float]:
    """Advent aceitando a proposta: aporte em 2022, dividendos recebidos e o cheque do fundo no ano de entrada."""
    f = {2022: -m.aporte_advent}
    for a in range(2023, m.ano_entrada + 1):
        f[a] = m.div_advent[a]
    f[m.ano_entrada] += m.cheque
    return f


def fluxos_advent_recusa(m: ModeloTigre, ano_venda: int, multiplo: float) -> dict[int, float]:
    """Advent recusando e vendendo os 25% sozinha depois, no caso standalone (sem as teses)."""
    f = {2022: -m.aporte_advent}
    for a in range(2023, ano_venda + 1):
        f[a] = m.div_advent[a]
    f[ano_venda] += m.participacao * (multiplo * m.ebitda_sa[ano_venda] - m.nd_sa[ano_venda])
    return f


def retorno_advent(m: ModeloTigre, fluxos: dict[int, float]) -> dict[str, float]:
    """TIR nominal, TIR real e MOIC de um fluxo da Advent.

    A TIR real usa o IPCA médio simples dos anos do investimento, como o modelo (`Deal e Retornos!E98`).
    """
    anos = list(range(min(fluxos), max(fluxos) + 1))
    lista = [fluxos.get(a, 0.0) for a in anos]
    t = tir(lista)
    ipca = float(np.mean([m.ipca[a] for a in anos]))
    return {"tir": t, "moic": moic(lista), "ipca_medio": ipca, "tir_real": tir_real(t, ipca)}


# ------------------------------------------------------------------------------------- robustez (modelo reduzido)
def _participacoes(m: ModeloTigre) -> dict[str, dict[int, float]]:
    """Peso de cada tese no EBITDA incremental de cada ano (rateio de dividendo e dívida incrementais)."""
    tot = {a: sum(m.delta_ebitda[t][a] for t in TESES) for a in m.delta_div}
    return {t: {a: (m.delta_ebitda[t][a] / tot[a] if tot[a] else 0.0) for a in tot} for t in TESES}


def incrementais_por_tese(m: ModeloTigre, atraso: int = 0) -> dict[str, dict[str, dict[int, float]]]:
    """EBITDA, dividendo e dívida incrementais de cada tese, com atraso opcional de `atraso` anos.

    Returns:
        {tese: {"ebitda": {ano: v}, "div": {...}, "nd": {...}}} para os anos 2026-2032.
    """
    w = _participacoes(m)
    anos = sorted(m.delta_div)
    out = {}
    for t in TESES:
        def desloca(serie: dict[int, float]) -> dict[int, float]:
            return {a: (serie[a - atraso] if a - atraso in serie else 0.0) for a in anos}
        out[t] = {
            "ebitda": desloca(m.delta_ebitda[t]),
            "div": desloca({a: w[t][a] * m.delta_div[a] for a in anos}),
            "nd": desloca({a: w[t][a] * m.delta_nd[a] for a in anos}),
        }
    return out


def series_cenario(m: ModeloTigre, execucao: Mapping[str, float], atraso: int = 0) -> tuple[dict, dict, dict]:
    """Séries (EBITDA, dívida líquida, dividendos) com cada tese executada na fração indicada.

    Args:
        m: modelo carregado.
        execucao: {"LATAM": x, "EUA": x, "Brasil": x}, x em [0, 1] (1 = como no deck).
        atraso: anos de atraso de todas as teses.

    Returns:
        Três dicionários ano → valor (R$ mil), válidos até 2032.
    """
    inc = incrementais_por_tese(m, atraso)
    ebitda, nd, div = dict(m.ebitda_sa), dict(m.nd_sa), dict(m.div_sa)
    for t in TESES:
        x = execucao.get(t, 0.0)
        for a in inc[t]["ebitda"]:
            ebitda[a] += x * inc[t]["ebitda"][a]
            nd[a] += x * inc[t]["nd"][a]
            div[a] += x * inc[t]["div"][a]
    return ebitda, nd, div


def tir_cenario(m: ModeloTigre, execucao: Mapping[str, float], atraso: int = 0, multiplo: float | None = None,
                ano_saida: int | None = None) -> tuple[float, float]:
    """(TIR, MOIC) do fundo num cenário de execução parcial e/ou atrasada das teses."""
    e, n, d = series_cenario(m, execucao, atraso)
    return retorno(fluxos_fundo(m, e, n, d, ano_saida=ano_saida, multiplo=multiplo))


def execucao_minima(m: ModeloTigre, tir_alvo: float, atraso: int = 0, multiplo: float | None = None) -> float | None:
    """Menor fração uniforme de execução das três teses que entrega a TIR-alvo (None se nem 100% entrega)."""
    def f(x: float) -> float:
        return tir_cenario(m, {t: x for t in TESES}, atraso, multiplo)[0] - tir_alvo
    if f(1.0) < 0:
        return None
    if f(0.0) >= 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        meio = (lo + hi) / 2
        lo, hi = (lo, meio) if f(meio) >= 0 else (meio, hi)
    return hi


def monte_carlo(m: ModeloTigre, n: int, beta_execucao: tuple[float, float], multiplo_triangular: tuple[float, float, float],
                prob_atraso: Mapping[int, float], semente: int = 2026) -> dict[str, np.ndarray]:
    """Simula TIR e MOIC com execução incerta de cada tese, atraso e múltiplo de saída (saída no ano do modelo).

    Args:
        m: modelo carregado.
        n: número de cenários.
        beta_execucao: parâmetros (a, b) da Beta da fração executada de cada tese, sorteada de forma independente.
        multiplo_triangular: (mínimo, moda, máximo) do EV/EBITDA de saída.
        prob_atraso: {anos de atraso: probabilidade}, comum às três teses no mesmo cenário.
        semente: semente do gerador, para reprodutibilidade.

    Returns:
        Dicionário com as amostras de "tir", "moic", "multiplo", "atraso" e a execução de cada tese.
    """
    rng = np.random.default_rng(semente)
    T, k = m.ano_saida, m.participacao
    anos = list(range(m.ano_entrada + 1, T + 1))
    x = {t: rng.beta(*beta_execucao, size=n) for t in TESES}
    mult = rng.triangular(*multiplo_triangular, size=n)
    atrasos = np.array(sorted(prob_atraso))
    p = np.array([prob_atraso[a] for a in atrasos], dtype=float)
    atraso = rng.choice(atrasos, size=n, p=p / p.sum())

    fluxos = np.zeros((n, len(anos) + 1))
    fluxos[:, 0] = -m.cheque
    for d in atrasos:
        sel = atraso == d
        inc = incrementais_por_tese(m, int(d))
        for j, a in enumerate(anos, start=1):
            div = m.div_sa[a] + sum(x[t][sel] * inc[t]["div"][a] for t in TESES)
            fluxos[sel, j] = k * div
        e_T = m.ebitda_sa[T] + sum(x[t][sel] * inc[t]["ebitda"][T] for t in TESES)
        nd_T = m.nd_sa[T] + sum(x[t][sel] * inc[t]["nd"][T] for t in TESES)
        fluxos[sel, -1] += k * (mult[sel] * e_T - nd_T)
    t_ = tir_vetorizada(fluxos)
    mo = fluxos[:, 1:].sum(axis=1) / m.cheque
    return {"tir": t_, "moic": mo, "multiplo": mult, "atraso": atraso} | {f"x_{t}": x[t] for t in TESES}
