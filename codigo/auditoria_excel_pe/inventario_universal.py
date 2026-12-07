"""Inventário universal e não destrutivo dos arquivos Excel do repositório.

Inclui formatos modernos e legados. Para OOXML, lê apenas o pacote ZIP/XML;
para .xls/.xlsb, registra metadados e hash, deixando explícita a limitação.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


EXTENSIONS = {".xlsx", ".xlsm", ".xlsb", ".xls", ".xltx", ".xltm"}
OOXML_EXTENSIONS = {".xlsx", ".xlsm", ".xltx", ".xltm"}
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "Tese.md").exists():
            return candidate
    raise FileNotFoundError("Tese.md não encontrado acima do diretório atual")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def category(relative: str, name: str) -> str:
    rel = relative.lower()
    low_name = name.lower()
    if rel.startswith("_arquivo/") or "backup" in rel or "antes_" in low_name:
        return "backup_historico"
    if rel == "excel_trainee_tigre.xlsx":
        return "modelo_ativo"
    if rel.startswith("07_referencias/excels/"):
        return "modelo_referencia"
    if rel.startswith("01_entregas/") or rel.startswith("teses_finais/deal_e_valuation/"):
        return "modelo_entrega"
    if rel.startswith(("03_setor/", "04_concorrentes/", "06_dados/")):
        return "fonte_dados"
    return "analise_auxiliar"


def ooxml_metadata(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "read_status": "ok",
        "sheet_count": None,
        "hidden_sheet_count": None,
        "sheet_names": [],
        "external_link_parts": 0,
        "defined_name_count": None,
        "has_vba": False,
        "chart_parts": 0,
        "pivot_table_parts": 0,
        "table_parts": 0,
        "data_table_count": 0,
        "calculation_mode": None,
        "iteration_enabled": None,
    }
    try:
        with zipfile.ZipFile(path) as package:
            names = package.namelist()
            result["external_link_parts"] = sum(
                item.startswith("xl/externalLinks/externalLink") and item.endswith(".xml")
                for item in names
            )
            result["has_vba"] = "xl/vbaProject.bin" in names
            result["chart_parts"] = sum(item.startswith("xl/charts/chart") and item.endswith(".xml") for item in names)
            result["pivot_table_parts"] = sum(
                item.startswith("xl/pivotTables/pivotTable") and item.endswith(".xml") for item in names
            )
            result["table_parts"] = sum(item.startswith("xl/tables/table") and item.endswith(".xml") for item in names)
            data_table_count = 0
            for item in names:
                if item.startswith("xl/worksheets/sheet") and item.endswith(".xml"):
                    sheet_xml = ET.fromstring(package.read(item))
                    data_table_count += sum(
                        formula.attrib.get("t") == "dataTable" for formula in sheet_xml.findall(".//m:f", NS)
                    )
            result["data_table_count"] = data_table_count
            workbook_xml = ET.fromstring(package.read("xl/workbook.xml"))
            sheets = workbook_xml.find("m:sheets", NS)
            sheet_rows = [] if sheets is None else list(sheets)
            result["sheet_count"] = len(sheet_rows)
            result["sheet_names"] = [item.attrib.get("name", "") for item in sheet_rows]
            result["hidden_sheet_count"] = sum(item.attrib.get("state", "visible") != "visible" for item in sheet_rows)
            defined_names = workbook_xml.find("m:definedNames", NS)
            result["defined_name_count"] = 0 if defined_names is None else len(list(defined_names))
            calculation = workbook_xml.find("m:calcPr", NS)
            if calculation is not None:
                result["calculation_mode"] = calculation.attrib.get("calcMode")
                result["iteration_enabled"] = calculation.attrib.get("iterate") in {"1", "true", "True"}
    except Exception as exc:
        result["read_status"] = f"limitado: {type(exc).__name__}: {exc}"
    return result


def discover(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in EXTENSIONS and not path.name.startswith("~$")
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    root = repo_root(Path.cwd().resolve())
    files = discover(root)
    rows: list[dict[str, Any]] = []
    by_hash: defaultdict[str, list[str]] = defaultdict(list)
    for path in files:
        relative = path.relative_to(root).as_posix()
        digest = sha256(path)
        by_hash[digest].append(relative)
        base: dict[str, Any] = {
            "path": relative,
            "name": path.name,
            "extension": path.suffix.lower(),
            "bytes": path.stat().st_size,
            "modified_utc": datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat(),
            "sha256": digest,
            "category": category(relative, path.name),
            "read_status": "metadados_e_hash_apenas",
            "sheet_count": None,
            "hidden_sheet_count": None,
            "sheet_names": [],
            "external_link_parts": None,
            "defined_name_count": None,
            "has_vba": None,
            "chart_parts": None,
            "pivot_table_parts": None,
            "table_parts": None,
            "data_table_count": None,
            "calculation_mode": None,
            "iteration_enabled": None,
        }
        if path.suffix.lower() in OOXML_EXTENSIONS:
            base.update(ooxml_metadata(path))
        rows.append(base)

    duplicate_groups = [paths for paths in by_hash.values() if len(paths) > 1]
    summary = {
        "file_count": len(rows),
        "by_extension": dict(Counter(row["extension"] for row in rows)),
        "by_category": dict(Counter(row["category"] for row in rows)),
        "exact_duplicate_group_count": len(duplicate_groups),
        "exact_duplicate_file_count": sum(len(group) for group in duplicate_groups),
    }
    payload = {"root": str(root), "summary": summary, "duplicates": duplicate_groups, "files": rows}
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = [
        "path", "name", "extension", "bytes", "modified_utc", "sha256", "category", "read_status", "sheet_count",
        "hidden_sheet_count", "external_link_parts", "defined_name_count", "has_vba", "chart_parts",
        "pivot_table_parts", "table_parts", "data_table_count", "calculation_mode", "iteration_enabled",
    ]
    with args.csv.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({field: row.get(field) for field in fields} for row in rows)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
