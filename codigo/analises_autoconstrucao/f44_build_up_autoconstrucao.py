# -*- coding: utf-8 -*-
"""F44 - build-up de reforma e autoconstrucao no Sul e Sudeste.

Baixa a PMC oficial do SIDRA, reconcilia as tres abordagens de mercado e
calcula somente o caixa incremental da decisao entre 2026 e 2033.

Uso:
    python codigo/analises_autoconstrucao/f44_build_up_autoconstrucao.py

Saidas:
    06_dados/web/pmc_uf/pmc_mensal_uf_2019_2026.csv
    06_dados/web/pmc_uf/pmc_anual_uf_2019_2026.csv
    teses_finais/Brasil/dados/autoconstrucao/f44_resultado.json
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import urllib.request
from copy import deepcopy
from pathlib import Path
from typing import Any


RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "Tese.md").exists())
PASTA_PMC = RAIZ / "06_dados" / "web" / "pmc_uf"
PASTA_SAIDA = RAIZ / "teses_finais" / "Brasil" / "dados" / "autoconstrucao"
URL_SIDRA = (
    "https://apisidra.ibge.gov.br/values/t/8757/n1/all/n3/all/v/7169/"
    "p/201901-202607/c11046/56732?formato=json"
)
UFS_SSE = ("SP", "RJ", "MG", "ES", "PR", "SC", "RS")
UF_SIGLA = {
    "Rondônia": "RO", "Acre": "AC", "Amazonas": "AM", "Roraima": "RR", "Pará": "PA", "Amapá": "AP",
    "Tocantins": "TO", "Maranhão": "MA", "Piauí": "PI", "Ceará": "CE", "Rio Grande do Norte": "RN",
    "Paraíba": "PB", "Pernambuco": "PE", "Alagoas": "AL", "Sergipe": "SE", "Bahia": "BA",
    "Minas Gerais": "MG", "Espírito Santo": "ES", "Rio de Janeiro": "RJ", "São Paulo": "SP",
    "Paraná": "PR", "Santa Catarina": "SC", "Rio Grande do Sul": "RS", "Mato Grosso do Sul": "MS",
    "Mato Grosso": "MT", "Goiás": "GO", "Distrito Federal": "DF", "Brasil": "BR",
}
REGIAO = {
    "RO": "Norte", "AC": "Norte", "AM": "Norte", "RR": "Norte", "PA": "Norte", "AP": "Norte", "TO": "Norte",
    "MA": "Nordeste", "PI": "Nordeste", "CE": "Nordeste", "RN": "Nordeste", "PB": "Nordeste",
    "PE": "Nordeste", "AL": "Nordeste", "SE": "Nordeste", "BA": "Nordeste",
    "MG": "Sudeste", "ES": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "SC": "Sul", "RS": "Sul",
    "MS": "Centro-Oeste", "MT": "Centro-Oeste", "GO": "Centro-Oeste", "DF": "Centro-Oeste",
}


BASE: dict[str, Any] = {
    "anos": list(range(2026, 2034)),
    "receita_brasil_2024_rs_mi": 2946.926,  # Tigre, DFP 2024, segmento Brasil
    "mix_balcao": 0.641,  # conversa com a CFO, dado superficial; sem abertura auditada
    "share_balcao_ponto_partida": 0.35,  # premissa do autor: tratar como verdadeira na tese
    "setor_tubos_2024_rs_mi": 10700.0,  # IBGE/ABRAMAT/IBPVC, Setor_demanda
    "construcao_no_setor": 0.801,  # IBPVC 2024
    "varejo_mais_atacado": 0.801,  # ABRAMAT 2024: varejo 49,7% + atacado 30,4%
    "tubos_conexoes_construcao_kt": 461.0,  # IBPVC 2024 corrigido: 576+85=661; construcao ~461
    "preco_tigre_2025_rs_kg": 20.03,  # receita consolidada / volume, proxy de preco
    "margem_ebitda_incremental": 0.228,
    "ir_csll": 0.243,
    "wacc": 0.1555,
    "pmr_dias": 60.9371,
    "pme_dias": 88.9232,
    "pmp_dias": 58.0607,
    "cpv_sobre_receita": 2869.543 / 4928.547,
    "ipca_2025_realizado": 0.0426,
    "ipca": [0.042, 0.038, 0.035, 0.035, 0.035, 0.035, 0.035, 0.035],  # [est], trilha Focus do projeto
    "rampa_anos": 2,
}

SCENARIOS: dict[str, dict[str, Any]] = {
    "bear": {
        "crescimento_real_mercado": -0.010,
        "share_sem_final": 0.340,
        "share_com_final": 0.350,
        "custo_programa_rs_mi": [7.0] * 8,
    },
    "base": {
        "crescimento_real_mercado": 0.010,
        "share_sem_final": 0.325,
        "share_com_final": 0.350,
        "custo_programa_rs_mi": [6.0, 6.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0],
    },
    "bull": {
        "crescimento_real_mercado": 0.025,
        "share_sem_final": 0.315,
        "share_com_final": 0.350,
        "custo_programa_rs_mi": [8.0, 8.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0],
    },
}


def ler_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as arq:
        return list(csv.DictReader(arq))


def baixar_pmc() -> list[dict[str, str]]:
    req = urllib.request.Request(URL_SIDRA, headers={"User-Agent": "Codex-F44/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))
    linhas: list[dict[str, str]] = []
    for item in dados[1:]:
        if item.get("V") in {None, "", "-", "...", "X"}:
            continue
        nome = item["D1N"]
        sigla = UF_SIGLA.get(nome)
        if sigla is None:
            continue
        linhas.append({
            "uf": sigla,
            "localidade": nome,
            "periodo": item["D3C"],
            "ano": item["D3C"][:4],
            "mes": item["D3C"][4:],
            "indice_volume_2022_100": item["V"],
            "tabela": "8757",
            "variavel": "7169",
            "categoria": "56732",
            "fonte": "IBGE SIDRA, PMC",
            "url": URL_SIDRA,
            "data_extracao": "2026-10-18",
        })
    return linhas


def salvar_pmc(linhas: list[dict[str, str]]) -> list[dict[str, Any]]:
    PASTA_PMC.mkdir(parents=True, exist_ok=True)
    mensal = PASTA_PMC / "pmc_mensal_uf_2019_2026.csv"
    with mensal.open("w", encoding="utf-8-sig", newline="") as arq:
        w = csv.DictWriter(arq, fieldnames=list(linhas[0]))
        w.writeheader(); w.writerows(linhas)

    grupos: dict[tuple[str, int], list[float]] = {}
    for r in linhas:
        grupos.setdefault((r["uf"], int(r["ano"])), []).append(float(r["indice_volume_2022_100"]))
    anual: list[dict[str, Any]] = []
    for (uf, ano), valores in sorted(grupos.items()):
        if ano < 2026 and len(valores) != 12:
            continue
        anual.append({
            "uf": uf, "ano": ano, "meses": len(valores), "indice_medio": statistics.mean(valores),
            "base": "media mensal; 2026 = jan-jul", "fonte": "IBGE SIDRA tabela 8757, variavel 7169, categoria 56732",
            "data_extracao": "2026-10-18",
        })
    with (PASTA_PMC / "pmc_anual_uf_2019_2026.csv").open("w", encoding="utf-8-sig", newline="") as arq:
        w = csv.DictWriter(arq, fieldnames=list(anual[0]))
        w.writeheader(); w.writerows(anual)
    return anual


def dados_geograficos(anual: list[dict[str, Any]], mensal: list[dict[str, str]]) -> tuple[list[dict[str, Any]], float]:
    fjp = {r["uf"]: r for r in ler_csv(RAIZ / "06_dados" / "base_trainee" / "t3_inadequacao_fjp_2023_uf.csv")}
    pnad = {r["uf"]: r for r in ler_csv(RAIZ / "06_dados" / "web" / "ibge_pnad_2025" / "poder_compra_reforma_uf_2025.csv")}
    pmc = {(r["uf"], r["ano"]): r for r in anual}
    pmc_mensal: dict[tuple[str, int], list[float]] = {}
    for r in mensal:
        ano = int(r["ano"])
        mes = int(r["mes"])
        if mes <= 7 and ano in (2025, 2026):
            pmc_mensal.setdefault((r["uf"], ano), []).append(float(r["indice_volume_2022_100"]))
    linhas: list[dict[str, Any]] = []
    poder_total = 0.0
    for uf, r in fjp.items():
        pct = float(r["inadequacao_edilicia_pct"]) / 100
        domicilios = float(r["inadequacao_edilicia_n"]) / pct if pct else 0.0
        renda = float(pnad[uf]["rendimento_domiciliar_per_capita_2025_rs"])
        poder = domicilios * renda
        poder_total += poder
        v21 = pmc.get((uf, 2021), {}).get("indice_medio")
        v25 = pmc.get((uf, 2025), {}).get("indice_medio")
        v26_7 = statistics.mean(pmc_mensal[(uf, 2026)]) if (uf, 2026) in pmc_mensal else None
        v25_7 = statistics.mean(pmc_mensal[(uf, 2025)]) if (uf, 2025) in pmc_mensal else None
        linhas.append({
            "uf": uf, "regiao": REGIAO[uf], "domicilios_urbanos_proxy": domicilios,
            "renda_domiciliar_per_capita_2025_rs": renda,
            "taxa_desocupacao_4t25_pct": float(pnad[uf]["taxa_desocupacao_4t25_pct"]),
            "inadequacao_edilicia_2023_n": float(r["inadequacao_edilicia_n"]),
            "inadequacao_edilicia_2023_pct": float(r["inadequacao_edilicia_pct"]),
            "poder_compra_proxy": poder,
            "pmc_2025_vs_2021_pct": (v25 / v21 - 1) if v21 and v25 else None,
            "pmc_jan_jul_2026_vs_2025_pct": (v26_7 / v25_7 - 1) if v25_7 and v26_7 else None,
        })
    for r in linhas:
        r["peso_poder_compra_nacional"] = r["poder_compra_proxy"] / poder_total
    peso_sse = sum(r["peso_poder_compra_nacional"] for r in linhas if r["uf"] in UFS_SSE)
    return linhas, peso_sse


def mercado_tres_metodos(peso_sse: float) -> list[dict[str, Any]]:
    receita_balcao = BASE["receita_brasil_2024_rs_mi"] * BASE["mix_balcao"]
    metodos = [
        {
            "metodo": "1 Tigre dividida pelo share",
            "brasil_rs_mi": receita_balcao / BASE["share_balcao_ponto_partida"],
            "conta": "R$ 2.946,9 mi x 64,1% / 35,0%",
            "forca": "baixa, porque 35% nao tem fonte primaria",
        },
        {
            "metodo": "2 Setor por canal",
            "brasil_rs_mi": BASE["setor_tubos_2024_rs_mi"] * BASE["construcao_no_setor"] * BASE["varejo_mais_atacado"],
            "conta": "R$ 10,7 bi x 80,1% construcao x 80,1% varejo mais atacado",
            "forca": "media, mas inclui pequena construtora que compra no atacado",
        },
        {
            "metodo": "3 Producao e preco",
            "brasil_rs_mi": BASE["tubos_conexoes_construcao_kt"] * BASE["varejo_mais_atacado"] * BASE["preco_tigre_2025_rs_kg"],
            "conta": "461 kt x 80,1% x R$ 20,03/kg",
            "forca": "media-baixa, porque o preco da Tigre e proxy do mercado",
        },
    ]
    for m in metodos:
        m["sul_sudeste_rs_mi"] = m["brasil_rs_mi"] * peso_sse
    metodos[0]["selecionado"] = True
    metodos[0]["motivo_selecao"] = "menor tamanho e, portanto, caso mais conservador"
    return metodos


def rampa(inicio: float, final: float, ano_indice: int, anos: int) -> float:
    return inicio + (final - inicio) * min((ano_indice + 1) / anos, 1.0)


def modelar(cenario: str, mercado_sse_2024: float, override: dict[str, Any] | None = None) -> dict[str, Any]:
    p = deepcopy(SCENARIOS[cenario])
    if override:
        p.update(override)
    nwc_sobre_receita = (
        BASE["pmr_dias"] + (BASE["pme_dias"] - BASE["pmp_dias"]) * BASE["cpv_sobre_receita"]
    ) / 365
    linhas = []
    receita_incremental_anterior = 0.0
    vpl = 0.0
    vp_lucro_antes_custo = 0.0
    vp_custo_pos_imposto = 0.0
    vp_giro = 0.0
    for i, ano in enumerate(BASE["anos"]):
        mercado_real = mercado_sse_2024 * (1 + p["crescimento_real_mercado"]) ** (i + 2)
        indice_preco = (1 + BASE["ipca_2025_realizado"]) * math.prod(1 + x for x in BASE["ipca"][: i + 1])
        mercado_nominal = mercado_real * indice_preco
        share_sem = rampa(BASE["share_balcao_ponto_partida"], p["share_sem_final"], i, BASE["rampa_anos"])
        share_com = rampa(BASE["share_balcao_ponto_partida"], p["share_com_final"], i, BASE["rampa_anos"])
        receita_incremental = mercado_nominal * (share_com - share_sem)
        ebitda_bruto = receita_incremental * BASE["margem_ebitda_incremental"]
        custo = p["custo_programa_rs_mi"][i]
        ebitda_liquido = ebitda_bruto - custo
        imposto = max(ebitda_liquido, 0.0) * BASE["ir_csll"]
        lucro = ebitda_liquido - imposto
        delta_giro = (receita_incremental - receita_incremental_anterior) * nwc_sobre_receita
        caixa = lucro - delta_giro
        fator = 1 / ((1 + BASE["wacc"]) ** (i + 1))
        vp = caixa * fator
        vpl += vp
        vp_lucro_antes_custo += ebitda_bruto * (1 - BASE["ir_csll"]) * fator
        vp_custo_pos_imposto += custo * (1 - BASE["ir_csll"]) * fator
        vp_giro += delta_giro * fator
        linhas.append({
            "ano": ano, "mercado_sse_nominal_rs_mi": mercado_nominal, "share_sem": share_sem, "share_com": share_com,
            "receita_incremental_rs_mi": receita_incremental, "ebitda_bruto_rs_mi": ebitda_bruto,
            "custo_decisao_rs_mi": custo, "ebitda_liquido_rs_mi": ebitda_liquido,
            "ir_csll_rs_mi": imposto, "lucro_incremental_rs_mi": lucro, "delta_giro_rs_mi": delta_giro,
            "caixa_incremental_rs_mi": caixa, "fator_desconto": fator, "vp_caixa_rs_mi": vp,
        })
        receita_incremental_anterior = receita_incremental
    return {
        "cenario": cenario, "premissas": p, "nwc_sobre_receita": nwc_sobre_receita, "anos": linhas,
        "vpl_rs_mi": vpl,
        "receita_incremental_acumulada_rs_mi": sum(x["receita_incremental_rs_mi"] for x in linhas),
        "ebitda_liquido_acumulado_rs_mi": sum(x["ebitda_liquido_rs_mi"] for x in linhas),
        "caixa_incremental_acumulado_rs_mi": sum(x["caixa_incremental_rs_mi"] for x in linhas),
        "ponte_vpl": {
            "vp_lucro_operacional_apos_imposto_rs_mi": vp_lucro_antes_custo,
            "menos_vp_custo_decisao_apos_imposto_rs_mi": vp_custo_pos_imposto,
            "menos_vp_giro_rs_mi": vp_giro,
            "vpl_recomposto_rs_mi": vp_lucro_antes_custo - vp_custo_pos_imposto - vp_giro,
            "diferenca_rs_mi": vpl - (vp_lucro_antes_custo - vp_custo_pos_imposto - vp_giro),
        },
    }


def sensibilidades(mercado: float) -> tuple[list[dict[str, float]], list[dict[str, Any]]]:
    heatmap = []
    for delta_pp in (1, 2, 3, 4, 5):
        for custo in (2, 4, 6, 8, 10):
            r = modelar("base", mercado, {
                "share_sem_final": 0.35 - delta_pp / 100,
                "share_com_final": 0.35,
                "custo_programa_rs_mi": [float(custo)] * 8,
            })
            heatmap.append({"delta_share_pp": delta_pp, "custo_anual_rs_mi": custo, "vpl_rs_mi": r["vpl_rs_mi"]})
    base = modelar("base", mercado)["vpl_rs_mi"]
    testes = {
        "crescimento real": ("crescimento_real_mercado", -0.01, 0.025),
        "share mantido com decisao": ("share_com_final", 0.340, 0.350),
        "erosao sem decisao": ("share_sem_final", 0.315, 0.340),
        "custo anual": ("custo_programa_rs_mi", [8.0] * 8, [3.0] * 8),
    }
    tornado = []
    for nome, (chave, baixo, alto) in testes.items():
        lo = modelar("base", mercado, {chave: baixo})["vpl_rs_mi"]
        hi = modelar("base", mercado, {chave: alto})["vpl_rs_mi"]
        tornado.append({"premissa": nome, "vpl_baixo_rs_mi": lo, "vpl_alto_rs_mi": hi, "amplitude_rs_mi": abs(hi - lo), "vpl_base_rs_mi": base})
    tornado.sort(key=lambda x: x["amplitude_rs_mi"], reverse=True)
    return heatmap, tornado


def main() -> None:
    mensal = baixar_pmc()
    anual = salvar_pmc(mensal)
    geografia, peso_sse = dados_geograficos(anual, mensal)
    metodos = mercado_tres_metodos(peso_sse)
    mercado_sse = metodos[0]["sul_sudeste_rs_mi"]
    cenarios = {nome: modelar(nome, mercado_sse) for nome in SCENARIOS}
    heatmap, tornado = sensibilidades(mercado_sse)
    brasil_2021 = next(r["indice_medio"] for r in anual if r["uf"] == "BR" and r["ano"] == 2021)
    brasil_2025 = next(r["indice_medio"] for r in anual if r["uf"] == "BR" and r["ano"] == 2025)
    br_mensal = [x for x in mensal if x["uf"] == "BR" and int(x["mes"]) <= 7]
    brasil_2026_7 = statistics.mean(float(x["indice_volume_2022_100"]) for x in br_mensal if x["ano"] == "2026")
    brasil_2025_7 = statistics.mean(float(x["indice_volume_2022_100"]) for x in br_mensal if x["ano"] == "2025")
    resultado = {
        "data_corte": "2026-10-18",
        "status": "estimativa paramétrica; não é underwriting aprovado",
        "fontes_primarias_novas": [{"fonte": "IBGE SIDRA", "tabela": 8757, "variavel": 7169, "categoria": 56732, "url": URL_SIDRA}],
        "base": BASE,
        "pmc_reconciliacao": {
            "brasil_2025_vs_2021_pct": brasil_2025 / brasil_2021 - 1,
            "brasil_jan_jul_2026_vs_2025_pct": brasil_2026_7 / brasil_2025_7 - 1,
            "nota": "comparação de médias mensais no mesmo período, janeiro a julho",
        },
        "peso_sul_sudeste_proxy": peso_sse,
        "mercado_tres_metodos": metodos,
        "geografia": geografia,
        "cenarios": cenarios,
        "heatmap": heatmap,
        "tornado": tornado,
        "breakeven": {
            "observacao": "resolvido numericamente no heatmap; com custo anual de R$ 6 mi, o VPL muda de sinal entre 1 e 2 p.p. de share",
        },
        "conclusao": {
            "perdeu_fatia_brasil": "provavel e sustentado pela divergencia Tigre consolidada versus PIM/PMC e pelo crescimento da Krona",
            "perdeu_fatia_sul_sudeste": "limitado; a Tigre nao publica volume ou receita por UF/regiao",
            "causa": "preco e canal sao os indicios mais fortes; prazo e alavanca plausivel, mas a cronologia nao prova gatilho",
            "decisao": "defender 35% com prazo e rebate por sell-out apenas em coortes de lojas sob risco, programa de instalador e meta de disponibilidade; sem desconto linear",
        },
    }
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    out = PASTA_SAIDA / "f44_resultado.json"
    out.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SIDRA mensal: {len(mensal)} linhas")
    print(f"Peso Sul e Sudeste [est]: {peso_sse:.2%}")
    for nome, r in cenarios.items():
        print(f"{nome}: VPL R$ {r['vpl_rs_mi']:.1f} mi | receita acumulada R$ {r['receita_incremental_acumulada_rs_mi']:.1f} mi | caixa R$ {r['caixa_incremental_acumulado_rs_mi']:.1f} mi")
    print(f"Ponte VPL base, diferenca: {cenarios['base']['ponte_vpl']['diferenca_rs_mi']:.10f}")
    print(out)


if __name__ == "__main__":
    main()
