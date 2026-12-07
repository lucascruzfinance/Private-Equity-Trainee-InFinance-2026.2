# -*- coding: utf-8 -*-
"""F54 (21/10/2026) — Irrigação por região: Sudeste, Sul e Nordeste com rigor; Norte e Centro-Oeste mais leves.

Junta o que o projeto já tinha (Censo Agro 2017 por município e método, SIDRA 6857, em 05_analises_e_teses/possivel_ma/dados;
ANA pivôs 2022 e IBPVC 2024 na aba Setor_Agro) com o crédito rural de investimento em irrigação por UF (BCB, SICOR,
InvestRegiaoUFProduto, 2021, 2024 e 2025; 2022 e 2023 deram erro no servidor) e o Proirriga do BNDES (safra 2025/26).

O mercado de PVC do agro (IBPVC, 67 kt em 2024) é rateado por região com duas chaves:
  chave de estoque = Σ área por método (Censo 2017) × intensidade relativa de tubo [premissa, sem kg/ha publicado]
  chave de fluxo   = crédito rural de investimento em irrigação de 2024 e 2025 (SICOR)
e a recomendada é a média. Saídas em teses_finais/Brasil/dados/irrigacao/f54/ e mapas_f54/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
sys.path.insert(0, str(RAIZ / "codigo" / "mapas"))
from _comum import centroides_municipios, dist_min_km, plantas_tigre_br_ativas  # noqa: E402

OUT = RAIZ / "teses_finais" / "Brasil" / "dados" / "irrigacao" / "f54"
MAPS = RAIZ / "teses_finais" / "Brasil" / "dados" / "irrigacao" / "mapas_f54"
OUT.mkdir(parents=True, exist_ok=True)
MAPS.mkdir(parents=True, exist_ok=True)
REG = {"RO": "Norte", "AC": "Norte", "AM": "Norte", "RR": "Norte", "PA": "Norte", "AP": "Norte", "TO": "Norte", "MA": "Nordeste", "PI": "Nordeste",
       "CE": "Nordeste", "RN": "Nordeste", "PB": "Nordeste", "PE": "Nordeste", "AL": "Nordeste", "SE": "Nordeste", "BA": "Nordeste", "MG": "Sudeste",
       "ES": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste", "PR": "Sul", "SC": "Sul", "RS": "Sul", "MS": "Centro-Oeste", "MT": "Centro-Oeste",
       "GO": "Centro-Oeste", "DF": "Centro-Oeste"}
ORDEM = ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]
# intensidade relativa de PVC por hectare irrigado, aspersão convencional = 1 [premissa, E4_P6 §5]:
# aspersão: linhas principal e laterais em PVC; localizada: PVC só na principal e na derivação (laterais em polietileno);
# pivô: PVC/PVC-O só na adutora (vãos de aço); superfície: canais, quase sem tubo; outros: métodos mistos
INTENS = {"asp_conv": 1.0, "localizada": 0.6, "pivo": 0.4, "superficie": 0.05, "outros": 0.3}
PVC_KT_2024 = 67.0          # IBPVC, Setor_Agro!B44
RECEITA_TIGRE_IRRIG_24 = 2946.926 * 0.067  # mix de 6,7% da receita Brasil 2024 (conversa com a CFO)
PRECO_PREGAO = 9.14         # R$/kg, tubo de rede em compras públicas (F29 P3)
PRECO_TIGRE = 20.037        # R$/kg, preço médio consolidado 2025 (Logistica!B8)
SHARE_MESTRE = 0.208        # share do resto do mercado (mestre §2.2)


def main():
    d = pd.read_csv(RAIZ / "05_analises_e_teses" / "possivel_ma" / "dados" / "demanda_agro_irrigacao.csv", dtype={"cod_mun": str})
    d["regiao"] = d["uf"].map(REG)
    d["outros"] = (d["area_irrig_total_ha"] - d[["area_localizada_ha", "area_asp_conv_ha", "area_pivo_central_ha", "area_superficie_ha"]].sum(axis=1)).clip(lower=0)
    d = d.rename(columns={"area_localizada_ha": "localizada", "area_asp_conv_ha": "asp_conv", "area_pivo_central_ha": "pivo",
                          "area_superficie_ha": "superficie", "area_irrig_total_ha": "total"})
    d["area_tubo_eq"] = sum(d[k] * w for k, w in INTENS.items())
    # distância à fábrica de tubos da Tigre mais próxima (Joinville, Rio Claro, Escada, Manaus)
    cen = centroides_municipios()
    plantas = plantas_tigre_br_ativas(incluir_indicio=False)
    d["dist_tigre_km"] = [dist_min_km(*cen[c], plantas) if c in cen else np.nan for c in d["cod_mun"]]
    d["dentro_600"] = d["dist_tigre_km"] <= 600

    sic = pd.read_csv(OUT / "sicor_invest_uf_produto_2021_2025.csv", dtype={"AnoEmissao": str})
    irr = sic[sic["nomeProduto"].str.upper().str.contains("IRRIG")]
    cred = irr.pivot_table(index="nomeUF", columns="AnoEmissao", values="VlInvest", aggfunc="sum").fillna(0) / 1e6
    cred.columns = [f"cred_{c}" for c in cred.columns]
    cred["regiao"] = cred.index.map(REG)

    met = ["total", "localizada", "asp_conv", "pivo", "superficie", "outros", "area_tubo_eq"]
    uf = d.groupby(["regiao", "uf"])[met].sum().reset_index().merge(cred.reset_index().rename(columns={"nomeUF": "uf"}), on=["uf", "regiao"], how="left").fillna(0)
    uf["dentro_600_tubo_eq"] = d[d["dentro_600"]].groupby("uf")["area_tubo_eq"].sum().reindex(uf["uf"]).fillna(0).values
    reg = uf.groupby("regiao")[met + ["cred_2021", "cred_2024", "cred_2025", "dentro_600_tubo_eq"]].sum().loc[ORDEM]
    reg["chave_estoque"] = reg["area_tubo_eq"] / reg["area_tubo_eq"].sum()
    reg["chave_fluxo"] = (reg["cred_2024"] + reg["cred_2025"]) / (reg["cred_2024"] + reg["cred_2025"]).sum()
    reg["chave_media"] = (reg["chave_estoque"] + reg["chave_fluxo"]) / 2
    reg["pct_dentro_600"] = reg["dentro_600_tubo_eq"] / reg["area_tubo_eq"]
    reg["pvc_kt_2024"] = PVC_KT_2024 * reg["chave_media"]
    reg["cred_cagr_21_25"] = (reg["cred_2025"] / reg["cred_2021"]) ** (1 / 4) - 1
    for k in ["localizada", "asp_conv", "pivo", "superficie", "outros"]:
        reg[f"pct_{k}"] = reg[k] / reg["total"]

    mercado = {
        "M1 receita Tigre ÷ share": RECEITA_TIGRE_IRRIG_24 / SHARE_MESTRE,
        "M2a IBPVC × preço de pregão": PVC_KT_2024 * PRECO_PREGAO,
        "M2b IBPVC × preço médio da Tigre": PVC_KT_2024 * PRECO_TIGRE,
    }
    share_impl = {k: RECEITA_TIGRE_IRRIG_24 / v for k, v in mercado.items()}

    uf.to_csv(OUT / "f54_uf.csv", index=False, encoding="utf-8-sig")
    reg.to_csv(OUT / "f54_regiao.csv", encoding="utf-8-sig")
    tot = reg[["total", "localizada", "asp_conv", "pivo", "superficie", "outros", "area_tubo_eq", "cred_2021", "cred_2024", "cred_2025"]].sum()
    res = {"intensidade": INTENS, "pvc_kt_2024": PVC_KT_2024, "receita_tigre_irrig_24": RECEITA_TIGRE_IRRIG_24, "mercado_br": mercado,
           "share_implicito": share_impl, "regiao": reg.round(4).to_dict(), "brasil": tot.round(1).to_dict(),
           "pct_dentro_600_br": float(reg["dentro_600_tubo_eq"].sum() / reg["area_tubo_eq"].sum())}
    (OUT / "f54_resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")

    # gráfico 1: área irrigada por método e região (Censo 2017)
    fig, ax = plt.subplots(figsize=(10, 5))
    cores = {"localizada": "#1f77b4", "asp_conv": "#2ca02c", "pivo": "#ff7f0e", "superficie": "#9467bd", "outros": "#c7c7c7"}
    nomes = {"localizada": "Localizada (gotejo e microaspersão)", "asp_conv": "Aspersão convencional", "pivo": "Pivô central",
             "superficie": "Superfície (inundação e sulcos)", "outros": "Outros"}
    base = np.zeros(len(ORDEM))
    for k in cores:
        v = reg[k].values / 1000
        ax.bar(ORDEM, v, bottom=base, color=cores[k], label=nomes[k])
        base += v
    ax.set_ylabel("mil hectares")
    ax.set_title("Área Irrigada por Método e Região [Mil Hectares]", fontweight="bold")
    ax.legend(fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Fonte: IBGE, Censo Agropecuário 2017, SIDRA 6857 (estabelecimentos). Outros = total menos os quatro métodos.", fontsize=7)
    fig.tight_layout()
    fig.savefig(MAPS / "f54_area_metodo_regiao.png", dpi=150)
    plt.close(fig)
    # gráfico 2: crédito de irrigação por região
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(ORDEM))
    for i, a in enumerate(["2021", "2024", "2025"]):
        v = reg[f"cred_{a}"].values
        ax.bar(x + (i - 1) * 0.27, v, width=0.27, label=a)
    ax.set_xticks(x, ORDEM)
    ax.set_ylabel("R$ milhões")
    ax.set_title("Crédito Rural de Investimento em Irrigação [R$ Milhões]", fontweight="bold")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Fonte: BCB, SICOR (InvestRegiaoUFProduto, produtos 'irrigação'); 2022 e 2023 indisponíveis na API em 21/10/2026.", fontsize=7)
    fig.tight_layout()
    fig.savefig(MAPS / "f54_credito_irrigacao_regiao.png", dpi=150)
    plt.close(fig)

    pd.set_option("display.width", 250)
    print(reg[["total", "localizada", "asp_conv", "pivo", "superficie", "area_tubo_eq", "chave_estoque", "chave_fluxo", "chave_media", "pvc_kt_2024",
               "pct_dentro_600", "cred_2021", "cred_2024", "cred_2025", "cred_cagr_21_25"]].round(3).to_string())
    print("mercado", {k: round(v, 1) for k, v in mercado.items()}, "share", {k: round(v, 3) for k, v in share_impl.items()})
    print("dentro 600 BR", round(res["pct_dentro_600_br"], 3))
    print(uf.sort_values("area_tubo_eq", ascending=False)[["uf", "regiao", "localizada", "asp_conv", "pivo", "area_tubo_eq", "cred_2025"]].head(12).round(0).to_string())


if __name__ == "__main__":
    main()
