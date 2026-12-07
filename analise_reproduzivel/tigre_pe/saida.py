"""Formatação de tabelas no terminal e gravação de CSV (I/O separado do cálculo)."""
from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path

SAIDAS = Path(__file__).resolve().parents[1] / "saidas"
TOL_REL = 1e-6


def pct(x: float, casas: int = 2) -> str:
    """0,2538 -> '25,38%' (padrão brasileiro)."""
    return f"{x * 100:.{casas}f}%".replace(".", ",")


def num(x: float, casas: int = 1) -> str:
    """1234567,8 -> '1.234.567,8'."""
    return f"{x:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def confere(calc: float, ref: float | None) -> str:
    """'confere' se a diferença relativa for menor que 1e-6; 'diverge' se não; '—' sem referência."""
    if ref is None:
        return "—"
    escala = max(abs(ref), 1e-9)
    return "confere" if abs(calc - ref) / escala < TOL_REL or abs(calc - ref) < 1e-9 else "DIVERGE"


def tabela(titulo: str, cabecalho: Sequence[str], linhas: Sequence[Sequence[object]]) -> None:
    """Imprime uma tabela alinhada."""
    linhas = [[str(c) for c in l] for l in linhas]
    larg = [max(len(str(h)), *(len(l[i]) for l in linhas)) for i, h in enumerate(cabecalho)]
    print(f"\n{titulo}\n" + "-" * (sum(larg) + 3 * len(larg)))
    print(" | ".join(str(h).ljust(w) for h, w in zip(cabecalho, larg)))
    for l in linhas:
        print(" | ".join(c.ljust(w) for c, w in zip(l, larg)))


def grava_csv(nome: str, cabecalho: Sequence[str], linhas: Sequence[Sequence[object]]) -> Path:
    """Grava um CSV em analise_reproduzivel/saidas/ (pasta ignorada pelo git) e devolve o caminho."""
    SAIDAS.mkdir(exist_ok=True)
    caminho = SAIDAS / nome
    with caminho.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cabecalho)
        w.writerows(linhas)
    return caminho
