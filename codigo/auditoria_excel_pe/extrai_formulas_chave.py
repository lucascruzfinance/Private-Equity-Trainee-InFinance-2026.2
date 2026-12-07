"""Extrai fórmulas-chave e seus rótulos de contexto sem editar o workbook."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


DEFAULT_FUNCTIONS = (
    "IRR",
    "XIRR",
    "NPV",
    "XNPV",
    "RATE",
    "PV",
    "CHOOSE",
    "SUMPRODUCT",
    "MIN",
    "MAX",
    "OFFSET",
    "INDIRECT",
    "TABLE",
)
DEFAULT_LABELS = (
    "IRR",
    "TIR",
    "MOIC",
    "NPV",
    "VPL",
    "SOURCES",
    "USES",
    "FONTES",
    "USOS",
    "ENTRY",
    "ENTRADA",
    "EXIT",
    "SAÍDA",
    "DEBT",
    "DÍVIDA",
    "CASH SWEEP",
    "SENSITIVITY",
    "SENSIBILIDADE",
    "ACQUISITION",
    "AQUISIÇÃO",
    "DIVESTITURE",
    "DESINVESTIMENTO",
    "SYNERGY",
    "SINERGIA",
)


def repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "Tese.md").exists():
            return candidate
    raise FileNotFoundError("Tese.md não encontrado")


def clean(value: Any, limit: int = 240) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def row_context(row_cells: tuple[Any, ...], column: int) -> list[dict[str, str]]:
    context = []
    for col in range(max(1, column - 5), min(len(row_cells), column + 3) + 1):
        source_cell = row_cells[col - 1]
        value = source_cell.value
        if value is not None and not (isinstance(value, str) and value.startswith("=")):
            context.append({"cell": source_cell.coordinate, "value": clean(value, 120)})
    return context


def inspect(path: Path, root: Path, functions: tuple[str, ...], labels: tuple[str, ...]) -> dict[str, Any]:
    function_re = re.compile(r"(?:^|[^A-Z0-9_.])(" + "|".join(map(re.escape, functions)) + r")\s*\(", re.I)
    label_re = re.compile("|".join(map(re.escape, labels)), re.I)
    error_re = re.compile(r"#REF!|#DIV/0!|#VALUE!|#NAME\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!", re.I)
    workbook = load_workbook(path, read_only=True, data_only=False, keep_links=True)
    report: dict[str, Any] = {
        "path": path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path),
        "sheets": [],
    }
    for worksheet in workbook.worksheets:
        formulas = []
        formula_errors = []
        label_hits = []
        for row in worksheet.iter_rows():
            row_cells = tuple(row)
            for cell in row_cells:
                value = cell.value
                if isinstance(value, str) and value.startswith("="):
                    if function_re.search(value):
                        formulas.append(
                            {
                                "cell": cell.coordinate,
                                "formula": clean(value),
                                "context": row_context(row_cells, cell.column),
                            }
                        )
                    if error_re.search(value):
                        formula_errors.append({"cell": cell.coordinate, "formula": clean(value)})
                elif isinstance(value, str) and label_re.search(value):
                    label_hits.append({"cell": cell.coordinate, "label": clean(value, 160)})
        if formulas or formula_errors or label_hits:
            report["sheets"].append(
                {
                    "name": worksheet.title,
                    "formulas": formulas,
                    "formula_errors": formula_errors,
                    "labels": label_hits,
                }
            )
    workbook.close()
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = repo_root(Path.cwd().resolve())
    reports = []
    for raw in args.paths:
        path = Path(raw)
        if not path.is_absolute():
            path = root / path
        reports.append(inspect(path.resolve(), root, DEFAULT_FUNCTIONS, DEFAULT_LABELS))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
