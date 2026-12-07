"""Matemática financeira sem dependências: TIR, MOIC e TIR real.

A TIR é achada por bisseção sobre o VPL. Para os fluxos de um fundo de PE (um aporte negativo no início e
recebimentos depois) o VPL é monotônico na taxa, então a raiz é única e a bisseção sempre converge, ao contrário
do método de Newton, que pode divergir com fluxos concentrados na saída.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def vpl(taxa: float, fluxos: Sequence[float]) -> float:
    """Valor presente líquido de fluxos anuais, com o primeiro fluxo na data zero.

    Args:
        taxa: taxa de desconto anual (0,25 = 25%).
        fluxos: fluxos de caixa por ano, começando no ano 0.

    Returns:
        O VPL na data zero.
    """
    return float(sum(f / (1.0 + taxa) ** t for t, f in enumerate(fluxos)))


def tir(fluxos: Sequence[float], lo: float = -0.99, hi: float = 10.0, tol: float = 1e-12) -> float:
    """Taxa interna de retorno anual por bisseção.

    Args:
        fluxos: fluxos anuais; precisa haver ao menos um negativo e um positivo.
        lo: limite inferior da busca.
        hi: limite superior da busca.
        tol: tolerância na taxa.

    Returns:
        A TIR anual.

    Raises:
        ValueError: se os fluxos não mudam de sinal ou a raiz não está no intervalo.
    """
    if not (any(f < 0 for f in fluxos) and any(f > 0 for f in fluxos)):
        raise ValueError("TIR indefinida: os fluxos precisam ter sinais opostos")
    f_lo, f_hi = vpl(lo, fluxos), vpl(hi, fluxos)
    if f_lo * f_hi > 0:
        raise ValueError("TIR fora do intervalo de busca")
    for _ in range(300):
        meio = (lo + hi) / 2.0
        f_meio = vpl(meio, fluxos)
        if abs(hi - lo) < tol:
            break
        if f_lo * f_meio <= 0:
            hi = meio
        else:
            lo, f_lo = meio, f_meio
    return (lo + hi) / 2.0


def tir_vetorizada(fluxos: np.ndarray, lo: float = -0.99, hi: float = 10.0, iteracoes: int = 100) -> np.ndarray:
    """TIR de muitos cenários de uma vez (uma linha por cenário), por bisseção vetorizada.

    Args:
        fluxos: matriz (n_cenarios, n_anos) de fluxos anuais.
        lo: limite inferior.
        hi: limite superior.
        iteracoes: passos de bisseção (100 passos dão precisão de máquina).

    Returns:
        Vetor com a TIR de cada cenário.
    """
    fluxos = np.asarray(fluxos, dtype=float)
    n = fluxos.shape[0]
    t = np.arange(fluxos.shape[1])
    a, b = np.full(n, lo), np.full(n, hi)

    def _vpl(r: np.ndarray) -> np.ndarray:
        return (fluxos / (1.0 + r[:, None]) ** t).sum(axis=1)

    fa = _vpl(a)
    for _ in range(iteracoes):
        m = (a + b) / 2.0
        fm = _vpl(m)
        esquerda = fa * fm <= 0
        b = np.where(esquerda, m, b)
        a = np.where(esquerda, a, m)
        fa = np.where(esquerda, fa, fm)
    return (a + b) / 2.0


def moic(fluxos: Sequence[float]) -> float:
    """Múltiplo sobre o capital investido: tudo o que entrou dividido por tudo o que saiu.

    Args:
        fluxos: fluxos do investidor (aportes negativos, recebimentos positivos).

    Returns:
        O MOIC.
    """
    investido = -sum(f for f in fluxos if f < 0)
    if investido == 0:
        raise ValueError("MOIC indefinido: não há aporte")
    return sum(f for f in fluxos if f > 0) / investido


def tir_real(tir_nominal: float, inflacao_media: float) -> float:
    """Converte TIR nominal em real pela equação de Fisher.

    Args:
        tir_nominal: TIR em termos nominais.
        inflacao_media: inflação média anual do período.

    Returns:
        A TIR real: (1 + nominal) / (1 + inflação) − 1.
    """
    return (1.0 + tir_nominal) / (1.0 + inflacao_media) - 1.0
