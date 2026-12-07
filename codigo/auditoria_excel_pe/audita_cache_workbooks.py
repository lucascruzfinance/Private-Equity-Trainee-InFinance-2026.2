"""Compara fórmulas cruas com valores salvos no cache do workbook.

Não recalcula nem salva os arquivos. Cache preenchido não prova que o Excel foi
recalculado recentemente; cache vazio também não prova que a fórmula esteja errada.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


def repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "Tese.md").exists():
            return candidate
    raise FileNotFoundError("Tese.md não encontrado")


def inspect(path: Path, root: Path) -> dict[str, Any]:
    formulas = load_workbook(path, read_only=True, data_only=False, keep_links=True)
    cached = load_workbook(path, read_only=True, data_only=True, keep_links=True)
    report: dict[str, Any] = {
        "path": path.relative_to(root).as_posix(),
        "formula_count": 0,
        "cached_blank_count": 0,
        "cached_error_count": 0,
        "cached_numeric_count": 0,
        "cached_text_count": 0,
        "blank_examples": [],
        "error_examples": [],
    }
    cached_by_name = {sheet.title: sheet for sheet in cached.worksheets}
    for worksheet in formulas.worksheets:
        cached_sheet = cached_by_name[worksheet.title]
        for formula_row, cached_row in zip(worksheet.iter_rows(), cached_sheet.iter_rows()):
            for cell, cached_cell in zip(formula_row, cached_row):
                if not (isinstance(cell.value, str) and cell.value.startswith("=")):
                    continue
                report["formula_count"] += 1
                saved = cached_cell.value
                if saved is None:
                    report["cached_blank_count"] += 1
                    if len(report["blank_examples"]) < 20:
                        report["blank_examples"].append(f"{worksheet.title}!{cell.coordinate}")
                elif cached_cell.data_type == "e" or (
                    isinstance(saved, str) and saved.startswith("#")
                ):
                    report["cached_error_count"] += 1
                    if len(report["error_examples"]) < 20:
                        report["error_examples"].append(
                            {"cell": f"{worksheet.title}!{cell.coordinate}", "value": str(saved)}
                        )
                elif isinstance(saved, (int, float)) and not isinstance(saved, bool):
                    report["cached_numeric_count"] += 1
                else:
                    report["cached_text_count"] += 1
    formulas.close()
    cached.close()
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
        reports.append(inspect(path.resolve(), root))
    target = args.output if args.output.is_absolute() else root / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
