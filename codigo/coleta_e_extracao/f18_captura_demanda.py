# -*- coding: utf-8 -*-
"""F18: separa necessidade social de demanda habitacional financiada.

Baixa dois snapshots oficiais, datados, do MCMV e cruza as contratações
2023-2026 com a base municipal já produzida na Fase 17. O resultado não é
TAM nem previsão de vendas da Tigre: é um indicador de existência de pagador.

Fontes oficiais (snapshots publicados pelo Ministério das Cidades):
- MCMV-FGTS sintético, referência 24/07/2026;
- MCMV subsidiado, referência 30/06/2026.

Uso:
    python 05_analises_e_teses/teses/calculos/f18_captura_demanda.py
"""

from __future__ import annotations

import io
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
BASE = ROOT / "05_analises_e_teses" / "possivel_ma" / "dados" / "demanda_habitacao.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"
OUTPUT = OUTPUT_DIR / "f18_municipios_necessidade_x_financiamento.csv"
SUMMARY = OUTPUT_DIR / "f18_resumo_mcmv.csv"

FGTS_URL = (
    "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/"
    "habitacao/programa-minha-casa-minha-vida/arquivos/"
    "mcmv_financ_sintetico_20260724_v2.zip"
)
OGU_URL = (
    "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/"
    "habitacao/programa-minha-casa-minha-vida/arquivos/"
    "mcmv_subsidiado_202606302.zip"
)


def _csv_from_zip(url: str, *, decimal: str = ".", thousands: str | None = None) -> pd.DataFrame:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if len(csv_names) != 1:
            raise ValueError(f"Esperado um CSV em {url}; encontrados: {csv_names}")
        with archive.open(csv_names[0]) as csv_file:
            return pd.read_csv(
                csv_file,
                sep=";",
                encoding="utf-8-sig",
                decimal=decimal,
                thousands=thousands,
                low_memory=False,
                dtype={"cod_ibge": "string"},
            )


def _normalize_code(series: pd.Series) -> pd.Series:
    # O subsidiado publica o código como 520.140; o FGTS, como 520140.
    return series.astype("string").str.replace(".", "", regex=False).str[:6]


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    demand = pd.read_csv(BASE)
    demand["cod_ibge_6"] = demand["cod_mun"].astype(str).str[:6]

    fgts = _csv_from_zip(FGTS_URL)
    required_fgts = {"cod_ibge", "num_ano", "qtd_uh_financiadas", "vlr_financiamento"}
    missing = required_fgts - set(fgts.columns)
    if missing:
        raise ValueError(f"Colunas ausentes no MCMV-FGTS: {sorted(missing)}")
    fgts["cod_ibge_6"] = _normalize_code(fgts["cod_ibge"])
    fgts_recent = fgts.loc[fgts["num_ano"].ge(2023)].copy()
    fgts_city = (
        fgts_recent.groupby("cod_ibge_6", as_index=False)
        .agg(
            fgts_uh_2023_jul26=("qtd_uh_financiadas", "sum"),
            fgts_valor_2023_jul26=("vlr_financiamento", "sum"),
        )
    )

    ogu = _csv_from_zip(OGU_URL, decimal=",", thousands=".")
    required_ogu = {"cod_ibge", "dt_assinatura", "qtd_uh", "qtd_uh_vigentes", "val_contratado_total"}
    missing = required_ogu - set(ogu.columns)
    if missing:
        raise ValueError(f"Colunas ausentes no MCMV-OGU: {sorted(missing)}")
    ogu["cod_ibge_6"] = _normalize_code(ogu["cod_ibge"])
    ogu["ano_assinatura"] = pd.to_datetime(
        ogu["dt_assinatura"], dayfirst=True, errors="coerce"
    ).dt.year
    ogu_recent = ogu.loc[ogu["ano_assinatura"].ge(2023)].copy()
    ogu_city = (
        ogu_recent.groupby("cod_ibge_6", as_index=False)
        .agg(
            ogu_uh_2023_jun26=("qtd_uh", "sum"),
            ogu_uh_vigentes_2023_jun26=("qtd_uh_vigentes", "sum"),
            ogu_valor_2023_jun26=("val_contratado_total", "sum"),
        )
    )

    merged = demand.merge(fgts_city, on="cod_ibge_6", how="left").merge(
        ogu_city, on="cod_ibge_6", how="left"
    )
    funding_columns = [
        "fgts_uh_2023_jul26",
        "fgts_valor_2023_jul26",
        "ogu_uh_2023_jun26",
        "ogu_uh_vigentes_2023_jun26",
        "ogu_valor_2023_jun26",
    ]
    merged[funding_columns] = merged[funding_columns].fillna(0)
    merged["mcmv_uh_2023_26"] = (
        merged["fgts_uh_2023_jul26"] + merged["ogu_uh_2023_jun26"]
    )
    merged["mcmv_uh_por_1000_dom"] = (
        merged["mcmv_uh_2023_26"] / merged["domicilios"] * 1_000
    )

    # Classificação analítica, não score: limiares explícitos e auditáveis.
    # Não usar como gráfico factual; serve para ordenar diligência comercial.
    high_need = merged["esg_inad_n"].ge(50_000)
    funded = merged["mcmv_uh_2023_26"].ge(5_000)
    merged["leitura_captura"] = "cauda / monitorar"
    merged.loc[high_need & funded, "leitura_captura"] = "necessidade + pagador observado"
    merged.loc[high_need & ~funded, "leitura_captura"] = "necessidade alta; pagador não provado"
    merged.loc[~high_need & funded, "leitura_captura"] = "pagador observado; necessidade menor"

    merged = merged.sort_values(
        ["leitura_captura", "mcmv_uh_2023_26", "esg_inad_n"],
        ascending=[True, False, False],
    )

    summary = pd.DataFrame(
        [
            {
                "metrica": "MCMV-FGTS: UH financiadas",
                "periodo": "jan/2023-jul/2026",
                "valor": int(fgts_recent["qtd_uh_financiadas"].sum()),
                "unidade": "unidades",
                "fonte": FGTS_URL,
            },
            {
                "metrica": "MCMV-OGU: UH contratadas",
                "periodo": "jan/2023-jun/2026",
                "valor": int(ogu_recent["qtd_uh"].sum()),
                "unidade": "unidades",
                "fonte": OGU_URL,
            },
            {
                "metrica": "MCMV-OGU: UH vigentes",
                "periodo": "jan/2023-jun/2026",
                "valor": int(ogu_recent["qtd_uh_vigentes"].sum()),
                "unidade": "unidades",
                "fonte": OGU_URL,
            },
        ]
    )
    return merged, summary


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    municipalities, summary = build()
    municipalities.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    summary.to_csv(SUMMARY, index=False, encoding="utf-8-sig")
    print(f"ok: {OUTPUT} ({len(municipalities):,} municípios)")
    print(summary[["metrica", "periodo", "valor"]].to_string(index=False))


if __name__ == "__main__":
    main()
