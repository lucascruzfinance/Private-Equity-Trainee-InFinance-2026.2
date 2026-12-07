from __future__ import annotations

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[2]
EUA = ROOT / "teses_finais" / "EUA"
DATA = EUA / "dados"


def read_csv(name: str) -> list[dict[str, str]]:
    path = DATA / name
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def as_float(value: str, field: str, row_id: str, failures: list[str]) -> float:
    try:
        return float(value)
    except ValueError:
        failures.append(f"{row_id}: {field} nao numerico: {value!r}")
        return 0.0


def valid_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def validate_cases(failures: list[str]) -> None:
    rows = read_csv("casos_operacionais_eua.csv")
    required = {
        "case_id",
        "case_name",
        "source_name",
        "source_url",
        "access_date",
        "locator",
        "result_status",
        "denominator",
        "comparability",
        "confidence",
        "use_allowed",
        "use_forbidden",
        "audit_status",
    }
    if not rows or not required.issubset(rows[0]):
        failures.append("casos_operacionais_eua.csv: schema incompleto")
        return

    ids = [row["case_id"] for row in rows]
    duplicates = [case_id for case_id, count in Counter(ids).items() if count > 1]
    if duplicates:
        failures.append(f"casos duplicados: {duplicates}")

    for row in rows:
        case_id = row["case_id"]
        if row["access_date"] != "2026-10-20":
            failures.append(f"{case_id}: data de acesso inesperada")
        if not row["locator"].strip():
            failures.append(f"{case_id}: localizador vazio")
        if row["audit_status"] == "not_refound":
            if row["result_status"] != "not_refound":
                failures.append(f"{case_id}: caso nao reencontrado sem result_status not_refound")
        elif not valid_url(row["source_url"]):
            failures.append(f"{case_id}: URL ausente ou invalida")
        if not row["result_unit"].strip():
            failures.append(f"{case_id}: unidade vazia")
        if not row["result_status"].strip():
            failures.append(f"{case_id}: realizado versus esperado ausente")
        if not row["denominator"].strip():
            failures.append(f"{case_id}: denominador vazio")


def validate_proxies(failures: list[str]) -> None:
    rows = read_csv("premissas_proxy_eua.csv")
    ids = [row["proxy_id"] for row in rows]
    duplicates = [proxy_id for proxy_id, count in Counter(ids).items() if count > 1]
    if duplicates:
        failures.append(f"proxies duplicadas: {duplicates}")

    additive_groups: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        proxy_id = row["proxy_id"]
        low = as_float(row["benchmark_low"], "benchmark_low", proxy_id, failures)
        high = as_float(row["benchmark_high"], "benchmark_high", proxy_id, failures)
        ceiling = as_float(row["capture_ceiling"], "capture_ceiling", proxy_id, failures)
        capture = as_float(row["base_capture"], "base_capture", proxy_id, failures)
        base_low = as_float(row["provisional_base_low"], "provisional_base_low", proxy_id, failures)
        base_high = as_float(row["provisional_base_high"], "provisional_base_high", proxy_id, failures)

        if low > high:
            failures.append(f"{proxy_id}: benchmark low maior que high")
        if ceiling > 0.90 and row["unit"] != "percent_of_inventory":
            failures.append(f"{proxy_id}: teto de captura acima de 90%")
        if capture > ceiling and row["unit"] != "percent_of_inventory":
            failures.append(f"{proxy_id}: captura base acima do teto")
        if base_low > low * max(capture, 1.0 if row["unit"] == "percent_of_inventory" else capture) + 1e-9:
            failures.append(f"{proxy_id}: base low excede benchmark vezes captura")
        if base_high > high * max(capture, 1.0 if row["unit"] == "percent_of_inventory" else capture) + 1e-9:
            failures.append(f"{proxy_id}: base high excede benchmark vezes captura")

        status = row["base_model_status"]
        label = row["label"]
        if "approved" in status and (base_low or base_high) and "[est]" not in label:
            failures.append(f"{proxy_id}: premissa numerica aprovada sem rotulo [est]")
        if row["headroom_status"] == "not_verified" and "approved" in status and "headroom" not in label:
            failures.append(f"{proxy_id}: base sem headroom nao sinalizada")
        if not row["double_count_group"].strip():
            failures.append(f"{proxy_id}: grupo de dupla contagem vazio")
        if "not_additive" not in status and "not_monetized" not in status and "blocked" not in status:
            additive_groups[row["double_count_group"]].append(proxy_id)

    conflicts = {group: values for group, values in additive_groups.items() if len(values) > 1}
    if conflicts:
        failures.append(f"grupos potencialmente aditivos duplicados: {conflicts}")


def validate_plan_and_data(failures: list[str]) -> None:
    plan = read_csv("plano_24_meses_eua.csv")
    data = read_csv("matriz_dados_internos_eua.csv")
    for row in plan:
        action_id = row["action_id"]
        start = int(row["start_month"])
        end = int(row["end_month"])
        if start < 0 or end > 24 or start > end:
            failures.append(f"{action_id}: janela fora de 0 a 24 meses")
        for field in ("owner", "kpi", "gate", "rollback"):
            if not row[field].strip():
                failures.append(f"{action_id}: {field} vazio")

    data_ids = [row["data_id"] for row in data]
    if len(data_ids) != len(set(data_ids)):
        failures.append("matriz de dados: IDs duplicados")
    if not any(row["field"] == "OTIF" for row in data):
        failures.append("matriz de dados: OTIF ausente")
    if not any(row["field"] == "fill rate" for row in data):
        failures.append("matriz de dados: fill rate ausente")
    if not any("G8" in row["gate"] for row in plan):
        failures.append("plano: gate G8 de lucratividade ausente")
    if not any("breakeven" in row["kpi"].lower() and "lucro" in row["kpi"].lower() for row in plan):
        failures.append("plano: KPI de breakeven e crescimento do lucro ausente")

    required_profit_fields = {
        "DRE gerencial Tigre USA",
        "baseline sem decisao",
        "ponte de resultado por alavanca",
    }
    actual_profit_fields = {row["field"] for row in data}
    missing_profit_fields = sorted(required_profit_fields - actual_profit_fields)
    if missing_profit_fields:
        failures.append(f"matriz de dados: campos de lucratividade ausentes: {missing_profit_fields}")


def validate_profitability_objective(failures: list[str]) -> None:
    report_raw = (EUA / "02_benchmarks_e_plano_operacional.md").read_text(encoding="utf-8-sig").lower()
    prompt_raw = (
        ROOT / "_arquivo" / "roteiro_fase_eua_p2_p3.md"
    ).read_text(encoding="utf-8-sig").lower()
    report = re.sub(r"\s+", " ", re.sub(r"[*_`]", "", report_raw))
    prompt = re.sub(r"\s+", " ", re.sub(r"[*_`]", "", prompt_raw))

    report_markers = ("prejuízo recorrente diminui", "ano de retorno ao lucro", "crescimento anual do lucro")
    for marker in report_markers:
        if marker not in report:
            failures.append(f"relatorio: objetivo de lucratividade ausente: {marker}")

    prompt_markers = ("lucro líquido cresce em cada ano", "gap para zero", "lucro e fcff acumulados")
    for marker in prompt_markers:
        if marker not in prompt:
            failures.append(f"Prompt 3: objetivo de lucratividade ausente: {marker}")

    stage_markers = (
        "fronteira desta etapa",
        "não calcula o valor exato em usd/brl",
        "estratégia recomendada e ordem de valor",
        "quanto a estratégia gera inicialmente",
        "como defender a estratégia",
    )
    combined = f"{prompt} {report}"
    for marker in stage_markers:
        if marker not in combined:
            failures.append(f"fronteira Prompt 2/3 ausente: {marker}")


def validate_local_links(failures: list[str]) -> None:
    report = EUA / "02_benchmarks_e_plano_operacional.md"
    text = report.read_text(encoding="utf-8-sig")
    for target in re.findall(r"\[[^]]+\]\(([^)]+)\)", text):
        if "://" in target or target.startswith("#"):
            continue
        resolved = (report.parent / target).resolve()
        if not resolved.exists():
            failures.append(f"link local quebrado: {target}")


def main() -> int:
    failures: list[str] = []
    validate_cases(failures)
    validate_proxies(failures)
    validate_plan_and_data(failures)
    validate_profitability_objective(failures)
    validate_local_links(failures)

    if failures:
        print(f"F49 EUA: {len(failures)} falha(s)")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print("F49 EUA: 0 falhas")
    print("- casos: URLs, localizadores, unidades, status e duplicatas conferidos")
    print("- proxies: captura <= 90%, headroom, [est] e dupla contagem conferidos")
    print("- plano: janelas, donos, KPIs, gates, rollback e G8 de lucratividade conferidos")
    print("- Prompt 3: prejuizo decrescente, breakeven, lucro crescente e gap sem plug conferidos")
    print("- fronteira: estrategia, impacto inicial e defesa no Prompt 2; retorno exato no Prompt 3")
    print("- links locais do relatorio conferidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
