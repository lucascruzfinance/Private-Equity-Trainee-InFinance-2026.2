"""04 · As contas das três teses, refeitas a partir das premissas da planilha.

    Tese I  · LATAM:  caixa da saída do Peru, receita/EBITDA/preço dos alvos, sinergia e valor criado (slides 12, 14, 15)
    Tese II · EUA:    ponte do EBITDA pelas alavancas, em US$ e em R$ (slide 19)
    Tese III· Brasil: breakeven do corte de preço contra a premissa de volume e o caso Supreme (slide 22)

Uso:
    python analise_reproduzivel/04_contas_das_teses.py [caminho do .xlsx]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tigre_pe import Planilha  # noqa: E402
from tigre_pe import teses as T  # noqa: E402
from tigre_pe.modelo import XLSX_PADRAO  # noqa: E402
from tigre_pe.saida import confere, grava_csv, num, pct, tabela  # noqa: E402


def _fmt(rotulo: str, v: float) -> str:
    if "(x)" in rotulo or "R$/US$" in rotulo:
        return f"{v:.2f}".replace(".", ",")
    if v < 1.5 and not rotulo.startswith(("EBITDA", "Caixa", "Receita", "Preço", "Sinergia", "Valor", "Portfólio", "Pedidos")):
        return pct(v, 1)
    return num(v, 1)


def main(xlsx: Path) -> int:
    p = Planilha(xlsx)
    divergencias, todas = 0, []
    for titulo, linhas in (("Tese I · LATAM (R$ mi)", T.tese_latam(p)), ("Tese II · EUA", T.tese_eua(p)),
                           ("Tese III · Brasil", T.tese_brasil(p))):
        saida = []
        for rot, calc, xl, origem in linhas:
            st = confere(calc, xl)
            divergencias += st == "DIVERGE"
            saida.append((rot, _fmt(rot, calc), _fmt(rot, xl) if xl is not None else "—", origem, st))
            todas.append((titulo, rot, calc, xl, origem, st))
        tabela(titulo, ("Conta", "Python", "Excel", "Origem", "Status"), saida)

    cortes, margens, calc, xl = T.grade_breakeven(p)
    tabela("Volume necessário para o corte se pagar: corte (linhas) × margem de contribuição (colunas)",
           ["Corte"] + [pct(mg, 1) for mg in margens],
           [[pct(c, 0)] + [pct(v, 1) for v in linha] for c, linha in zip(cortes, calc)])
    dif = max(abs(a - b) for r1, r2 in zip(calc, xl) for a, b in zip(r1, r2))
    print(f"\nGrade conferida com Ganho de Share Brasil!E80:I84 · maior diferença {dif:.1e}")
    grava_csv("contas_das_teses.csv", ("tese", "conta", "python", "excel", "origem", "status"), todas)
    return 1 if divergencias or dif > 1e-9 else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else XLSX_PADRAO))
