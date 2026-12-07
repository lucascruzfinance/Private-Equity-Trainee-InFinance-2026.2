"""Leitura do modelo financeiro publicado (somente leitura, valores em cache do Excel).

O workbook `Tigre l Trainee Private Equity l 2026.2.xlsx` é a fonte única deste pacote. Nada aqui altera o arquivo:
ele é aberto com `read_only=True` e `data_only=True`, e cada número carrega a célula de onde veio, para que qualquer
pessoa confira no Excel.

Unidades: R$ mil nas abas `Deal e Retornos` e `Football Field`; R$ mi nas abas de contas das teses (`LATAM Contas`,
`EUA Contas`). Valores nominais. Ano de entrada do fundo: 2026 (fechamento em jan/2027 no deck; o modelo trata a
entrada no fim de 2026, convenção anual).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import openpyxl
from openpyxl.utils import column_index_from_string, get_column_letter

RAIZ = Path(__file__).resolve().parents[2]
XLSX_PADRAO = RAIZ / "Tigre l Trainee Private Equity l 2026.2.xlsx"

# aba -> (última linha, última coluna) lidas; limita a leitura ao que o pacote usa
_ABAS = {
    "Painel de Controle": (40, 12),
    "Deal e Retornos": (235, 18),
    "Football Field": (30, 11),
    "LATAM Contas": (95, 8),
    "EUA Contas": (50, 9),
    "Ganho de Share Brasil": (95, 12),
}

ANOS = list(range(2022, 2036))           # colunas E..R da aba Deal e Retornos
_COL_ANO = {a: get_column_letter(5 + i) for i, a in enumerate(ANOS)}
TESES = ("LATAM", "EUA", "Brasil")        # ordem da cascata do modelo (Deal e Retornos!G27:G29)


class Planilha:
    """Cache {aba: {"E10": valor}} lido uma vez do Excel."""

    def __init__(self, caminho: Path | str = XLSX_PADRAO):
        self.caminho = Path(caminho)
        if not self.caminho.exists():
            raise FileNotFoundError(f"Modelo não encontrado: {self.caminho}")
        wb = openpyxl.load_workbook(self.caminho, read_only=True, data_only=True)
        self._v: dict[str, dict[str, object]] = {}
        for aba, (lin, col) in _ABAS.items():
            d = {}
            for linha in wb[aba].iter_rows(min_row=1, max_row=lin, max_col=col):
                for c in linha:
                    if c.value is not None and hasattr(c, "coordinate"):
                        d[c.coordinate] = c.value
            self._v[aba] = d
        wb.close()

    def v(self, aba: str, ref: str) -> float:
        val = self._v[aba].get(ref)
        if val is None:
            raise KeyError(f"{aba}!{ref} está vazia no cache do modelo")
        return val

    def serie(self, aba: str, linha: int, anos=ANOS) -> dict[int, float]:
        """Linha anual da aba Deal e Retornos (E = 2022 ... R = 2035)."""
        return {a: float(self._v[aba].get(f"{_COL_ANO[a]}{linha}") or 0.0) for a in anos}

    def grade(self, aba: str, canto: str, n_lin: int, n_col: int) -> list[list[float]]:
        col0 = column_index_from_string("".join(ch for ch in canto if ch.isalpha()))
        lin0 = int("".join(ch for ch in canto if ch.isdigit()))
        return [[float(self.v(aba, f"{get_column_letter(col0 + j)}{lin0 + i}")) for j in range(n_col)]
                for i in range(n_lin)]


@dataclass
class ModeloTigre:
    """Âncoras do modelo usadas no recálculo. R$ mil, salvo indicação."""

    planilha: Planilha
    # premissas do deal (Deal e Retornos)
    multiplo_entrada: float          # E10  EV/EBITDA 2026E
    multiplo_saida: float            # E12
    cheque: float                    # E14  R$ 1.600.000 mil
    participacao: float              # E18  25%
    ano_entrada: int                 # E22  2026
    ano_saida: int                   # E23  2030
    ebitda_2025: float               # E26
    ebitda_2026: float               # E27
    divida_liquida_2025: float       # E29
    equity_100: float                # E33
    ev_entrada: float                # E34
    multiplos_cenario: dict[str, float]  # L14:N14 bear/base/bull
    # séries anuais 2022-2035
    ebitda_sa: dict[int, float]      # linha 70  Modelo Standalone
    nd_sa: dict[int, float]          # linha 71
    div_sa: dict[int, float]         # linha 72
    div_advent: dict[int, float]     # linha 73  dividendos proporcionais aos 25% (sem o deal)
    ebitda_if: dict[int, float]      # linha 75  Modelo InFinance (com as três teses)
    nd_if: dict[int, float]          # linha 76
    div_if: dict[int, float]         # linha 77
    ipca: dict[int, float]           # linha 80
    # EBITDA incremental por tese, dividendos e dívida incrementais, 2026-2032 (linhas 222-226)
    delta_ebitda: dict[str, dict[int, float]]
    delta_div: dict[int, float]
    delta_nd: dict[int, float]
    aporte_advent: float             # E46  R$ 1.350.000 mil em 2022
    referencias: dict[str, object] = field(default_factory=dict)   # valores do Excel para conferir


def carrega(caminho: Path | str = XLSX_PADRAO) -> ModeloTigre:
    p = Planilha(caminho)
    D = "Deal e Retornos"
    anos_teses = list(range(2026, 2033))  # colunas E..K das linhas 221-226
    col_t = {a: get_column_letter(5 + i) for i, a in enumerate(anos_teses)}

    def linha_teses(n: int) -> dict[int, float]:
        return {a: float(p.v(D, f"{col_t[a]}{n}")) for a in anos_teses}

    ref = {
        "tir": p.v("Painel de Controle", "I15"),
        "moic": p.v("Painel de Controle", "I18"),
        "alavancagem_saida": p.v("Painel de Controle", "I13"),
        "tir_deal": p.v(D, "E120"), "moic_deal": p.v(D, "E121"),
        "equity_saida_fundo": p.v(D, "E111"),
        "tir_cascata": {k: p.v(D, f"L{n}") for k, n in
                        [("Standalone", 26), ("LATAM", 27), ("EUA", 28), ("Brasil", 29), ("Dividendo incremental", 30)]},
        "tir_alavancas": {k: p.v(D, f"L{n}") for k, n in
                          [("Geração de EBITDA", 49), ("Alavancagem", 50), ("Múltiplo", 51), ("Dividendos", 52)]},
        "grade_tir": p.grade(D, "E159", 7, 7), "grade_moic": p.grade(D, "E172", 7, 7),
        "grade_anos": list(range(2027, 2034)), "grade_multiplos": [p.v(D, f"{c}158") for c in "EFGHIJK"],
        "advent_tir": p.v(D, "E97"), "advent_tir_real": p.v(D, "E99"), "advent_moic": p.v(D, "E100"),
        "advent_sem_deal_tir": p.v(D, "E132"), "advent_sem_deal_moic": p.v(D, "E135"),
        "grade_advent": p.grade(D, "E211", 7, 7), "grade_advent_anos": list(range(2029, 2036)),
        "grade_advent_multiplos": [p.v(D, f"{c}210") for c in "EFGHIJK"],
        "football_field": {p.v("Football Field", f"C{n}"): (p.v("Football Field", f"E{n}"),
                                                            p.v("Football Field", f"F{n}"),
                                                            p.v("Football Field", f"G{n}")) for n in range(22, 28)},
        "premio_football_field": p.v("Football Field", "E17"),
    }
    return ModeloTigre(
        planilha=p,
        multiplo_entrada=p.v(D, "E10"), multiplo_saida=p.v(D, "E12"), cheque=p.v(D, "E14"),
        participacao=p.v(D, "E18"), ano_entrada=int(p.v(D, "E22")), ano_saida=int(p.v(D, "E23")),
        ebitda_2025=p.v(D, "E26"), ebitda_2026=p.v(D, "E27"), divida_liquida_2025=p.v(D, "E29"),
        equity_100=p.v(D, "E33"), ev_entrada=p.v(D, "E34"),
        multiplos_cenario={"Bear": p.v(D, "L14"), "Base": p.v(D, "M14"), "Bull": p.v(D, "N14")},
        ebitda_sa=p.serie(D, 70), nd_sa=p.serie(D, 71), div_sa=p.serie(D, 72), div_advent=p.serie(D, 73),
        ebitda_if=p.serie(D, 75), nd_if=p.serie(D, 76), div_if=p.serie(D, 77), ipca=p.serie(D, 80),
        delta_ebitda={"LATAM": linha_teses(222), "EUA": linha_teses(223), "Brasil": linha_teses(224)},
        delta_div=linha_teses(225), delta_nd=linha_teses(226),
        aporte_advent=p.v(D, "E46"),
        referencias=ref,
    )
