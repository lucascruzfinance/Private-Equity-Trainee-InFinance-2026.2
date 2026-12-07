"""01 · Recalcula em Python os retornos do deck e confere cada um contra a célula do Excel.

O que confere (todas as contas refeitas a partir das séries do modelo, sem ler a célula do resultado):
    - TIR e MOIC do fundo no caso base (slides 2, 27 e 28)
    - cascata da TIR por tese: standalone 16,4% → LATAM → EUA → Brasil → dividendo incremental → 25,4% (slide 2)
    - ponte do valor por alavanca: EBITDA, alavancagem, múltiplo e dividendos (aba Deal e Retornos)
    - retorno da Advent aceitando a proposta: TIR nominal 19,9%, real e MOIC (slide 25)
    - retorno da Advent recusando e vendendo em 2032 (caso de referência do modelo)
    - bear e bull do slide 28 (o que muda neles é só o múltiplo de saída)

Uso:
    python analise_reproduzivel/01_reconcilia_retornos.py [caminho do .xlsx]
Saída: tabela no terminal, `saidas/reconciliacao.csv` e código de saída 1 se alguma linha divergir.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tigre_pe import carrega  # noqa: E402
from tigre_pe import retornos as R  # noqa: E402
from tigre_pe.financas import tir_real  # noqa: E402
from tigre_pe.modelo import XLSX_PADRAO  # noqa: E402
from tigre_pe.saida import confere, grava_csv, num, pct, tabela  # noqa: E402


def main(xlsx: Path) -> int:
    m = carrega(xlsx)
    ref = m.referencias
    linhas: list[tuple[str, float, float | None, str, str]] = []   # (item, calculado, excel, célula, formato)

    t, mo = R.retorno(R.fluxos_fundo(m))
    linhas += [("TIR do fundo, caso base", t, ref["tir"], "Painel de Controle!I15", "pct"),
               ("MOIC do fundo, caso base", mo, ref["moic"], "Painel de Controle!I18", "x"),
               ("Equity do fundo na saída (R$ mil)", R.fluxos_fundo(m)[-1] - m.participacao * m.div_if[m.ano_saida],
                ref["equity_saida_fundo"], "Deal e Retornos!E111", "num"),
               ("Equity de 100% na entrada (R$ mil)", (m.multiplo_entrada * m.ebitda_2026 - m.divida_liquida_2025),
                m.equity_100, "Deal e Retornos!E33", "num")]

    celula_tese = {"Standalone": "L26", "LATAM": "L27", "EUA": "L28", "Brasil": "L29", "Dividendo incremental": "L30"}
    for k, v in R.cascata_por_tese(m).items():
        linhas.append((f"TIR acumulada · {k}", v, ref["tir_cascata"][k], f"Deal e Retornos!{celula_tese[k]}", "pct"))

    mapa = {"Geração de EBITDA": ("Geração de EBITDA", "L49"), "Alavancagem": ("Alavancagem", "L50"),
            "Expansão de múltiplo": ("Múltiplo", "L51"), "Dividendos": ("Dividendos", "L52")}
    for k, v in R.tir_por_alavanca(m).items():
        nome, cel = mapa[k]
        linhas.append((f"TIR acumulada por alavanca · {k}", v, ref["tir_alavancas"][nome], f"Deal e Retornos!{cel}", "pct"))

    adv = R.retorno_advent(m, R.fluxos_advent_aceita(m))
    linhas += [("Advent aceita · TIR nominal", adv["tir"], ref["advent_tir"], "Deal e Retornos!E97", "pct"),
               ("Advent aceita · TIR real (IPCA médio)", adv["tir_real"], ref["advent_tir_real"], "Deal e Retornos!E99", "pct"),
               ("Advent aceita · MOIC", adv["moic"], ref["advent_moic"], "Deal e Retornos!E100", "x")]
    sem = R.retorno_advent(m, R.fluxos_advent_recusa(m, 2032, m.multiplo_saida))
    linhas += [("Advent recusa e vende em 2032 a 8,4x · TIR", sem["tir"], ref["advent_sem_deal_tir"], "Deal e Retornos!E132", "pct"),
               ("Advent recusa e vende em 2032 a 8,4x · MOIC", sem["moic"], ref["advent_sem_deal_moic"], "Deal e Retornos!E135", "x")]

    todas = {t_: 1.0 for t_ in ("LATAM", "EUA", "Brasil")}
    for cen, deck in (("Bear", 0.219), ("Bull", 0.291)):
        tc, _ = R.tir_cenario(m, todas, multiplo=m.multiplos_cenario[cen])
        linhas.append((f"{cen} do slide 28 (só o múltiplo muda: " + f"{m.multiplos_cenario[cen]:.2f}".replace(".", ",") + "x)", tc, deck,
                       "deck, slide 28 (1 casa)", "pct1"))

    fmt = {"pct": pct, "pct1": lambda x: pct(x, 1), "x": lambda x: f"{x:.3f}x".replace(".", ","), "num": num}
    saida, n_div = [], 0
    for item, calc, xl, cel, f in linhas:
        status = confere(calc, xl) if f != "pct1" else ("confere" if abs(round(calc, 3) - xl) < 1e-9 else "DIVERGE")
        n_div += status == "DIVERGE"
        saida.append((item, fmt[f](calc), fmt[f](xl) if xl is not None else "—", cel, status))
    tabela("Reconciliação Python × Excel (R$ nominais)", ("Item", "Python", "Excel/deck", "Origem", "Status"), saida)

    # informação nova, que não está no deck: a TIR real do fundo
    ipca = sum(m.ipca[a] for a in range(m.ano_entrada + 1, m.ano_saida + 1)) / (m.ano_saida - m.ano_entrada)
    print(f"\nTIR real do fundo (cálculo deste repositório, IPCA médio 2027-2030 de {pct(ipca)}): {pct(tir_real(t, ipca))}")
    ponte = R.ponte_por_alavanca(m)
    print("Ponte do valor do fundo (R$ mi): " + " · ".join(f"{k} {num(v / 1000, 1)}" for k, v in ponte.items())
          + f" · Total recebido pelo fundo {num(sum(ponte.values()) / 1000, 1)}")

    caminho = grava_csv("reconciliacao.csv", ("item", "python", "excel", "origem", "status"),
                        [(i, c, x, o, confere(c, x)) for i, c, x, o, _ in linhas])
    print(f"\n{len(linhas) - n_div}/{len(linhas)} conferem · CSV: {caminho}")
    return 1 if n_div else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else XLSX_PADRAO))
