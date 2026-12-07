"""02 · Sensibilidades do retorno: ano × múltiplo de saída, com e sem as teses, e a decisão da Advent.

Reproduz as três grades da aba `Deal e Retornos` (TIR e MOIC do fundo, `E159:K165` e `E172:K178`; TIR da Advent se
recusar, `E211:K217`), conferindo as 147 células, e acrescenta duas que o deck não mostra:
    - a mesma grade **sem as teses** (o que o fundo ganha se pagar 8,4x e nada for executado);
    - o **prêmio de execução**: quantos pontos de TIR as teses valem em cada combinação.

Uso:
    python analise_reproduzivel/02_sensibilidades.py [caminho do .xlsx]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tigre_pe import carrega  # noqa: E402
from tigre_pe import retornos as R  # noqa: E402
from tigre_pe.modelo import XLSX_PADRAO  # noqa: E402
from tigre_pe.saida import grava_csv, pct, tabela  # noqa: E402


def _imprime(titulo: str, anos: list[int], mults: list[float], g: np.ndarray, f=pct) -> None:
    tabela(titulo, ["Saída \\ EV/EBITDA"] + [f"{x:.1f}x".replace(".", ",") for x in mults],
           [[str(a)] + [f(v) for v in linha] for a, linha in zip(anos, g)])


def main(xlsx: Path) -> int:
    m = carrega(xlsx)
    ref = m.referencias
    anos, mults = ref["grade_anos"], ref["grade_multiplos"]

    tir_if, moic_if = R.grade_saida(m, anos, mults)
    d1 = np.abs(tir_if - np.array(ref["grade_tir"])).max()
    d2 = np.abs(moic_if - np.array(ref["grade_moic"])).max()
    _imprime("TIR do fundo com as três teses (confere com Deal e Retornos!E159:K165)", anos, mults, tir_if)
    _imprime("MOIC do fundo com as três teses (confere com Deal e Retornos!E172:K178)", anos, mults, moic_if,
             lambda v: f"{v:.2f}x".replace(".", ","))

    # sem as teses: mesmo preço de entrada, séries do Modelo Standalone
    tir_sa = np.array([[R.tir(R.fluxos_fundo(m, m.ebitda_sa, m.nd_sa, m.div_sa, a, x)) for x in mults] for a in anos])
    _imprime("TIR do fundo SEM as teses, pagando o mesmo preço (não está no deck)", anos, mults, tir_sa)
    _imprime("Prêmio de execução: TIR com teses − TIR sem teses, em p.p. (não está no deck)", anos, mults,
             (tir_if - tir_sa) * 100, lambda v: f"{v:+.1f}".replace(".", ","))

    a_anos, a_mults = ref["grade_advent_anos"], ref["grade_advent_multiplos"]
    adv = np.array([[R.retorno_advent(m, R.fluxos_advent_recusa(m, a, x))["tir"] for x in a_mults] for a in a_anos])
    d3 = np.abs(adv - np.array(ref["grade_advent"])).max()
    aceita = R.retorno_advent(m, R.fluxos_advent_aceita(m))["tir"]
    _imprime(f"TIR da Advent se recusar e vender sozinha (confere com E211:K217) · aceitando hoje: {pct(aceita)}",
             a_anos, a_mults, adv)
    supera = [(a, x) for i, a in enumerate(a_anos) for j, x in enumerate(a_mults) if adv[i, j] > aceita]
    menor = min(x for _, x in supera) if supera else None
    if supera:
        txt = (f"{len(supera)} de {adv.size}; todas exigem saída a {menor:.1f}x ou mais "
               f"(o preço do fundo é {m.multiplo_entrada:.1f}x)").replace(".", ",")
        print(f"\nCombinações em que recusar supera aceitar: {txt}.")
    else:
        print("\nNenhuma combinação supera aceitar a proposta.")

    print(f"\nMaior diferença contra o Excel: TIR {d1:.1e} · MOIC {d2:.1e} · Advent {d3:.1e} (147 células)")
    for nome, g in (("grade_tir_com_teses.csv", tir_if), ("grade_moic_com_teses.csv", moic_if),
                    ("grade_tir_sem_teses.csv", tir_sa), ("grade_tir_advent_recusa.csv", adv)):
        lin_anos = a_anos if "advent" in nome else anos
        col = a_mults if "advent" in nome else mults
        grava_csv(nome, ["ano_saida"] + [f"{x:.4f}" for x in col], [[a] + list(map(float, r)) for a, r in zip(lin_anos, g)])
    return 0 if max(d1, d2, d3) < 1e-9 else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else XLSX_PADRAO))
