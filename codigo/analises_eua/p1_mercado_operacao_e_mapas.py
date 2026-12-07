"""Prompt 1 EUA: bases derivadas, validações e mapas diagnósticos.

Não altera Excel nem storytelling. Os dados manuais são sementes rastreáveis em
teses_finais/EUA/dados; séries públicas são baixadas de BLS/FRED.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import RAIZ  # noqa: E402


DADOS = RAIZ / "teses_finais" / "EUA" / "dados"
MAPAS = RAIZ / "teses_finais" / "EUA" / "mapas"
SERIES_V50 = RAIZ / "06_dados" / "web" / "series_v50"
ACESSO = "2026-10-19"
AZUL = "#0B3C5D"
LARANJA = "#D97706"
VERDE = "#14866D"
CINZA = "#8A94A3"
VERMELHO = "#B42318"


TITULOS = {
    "rede": (
        "Rede Industrial e Logística da Tigre nos EUA [locais]",
        "As três plantas cumprem papéis distintos e dependem de estoques regionais para sustentar prazo de entrega",
    ),
    "demanda": (
        "Demanda Residencial por Estado [mil licenças]",
        "Beaumont está no Oeste de maior demanda, enquanto Celina acessa o corredor de crescimento do Sul dos EUA",
    ),
    "ciclo": (
        "Ciclo Setorial e Receita da Tigre USA [índice]",
        "A receita caiu mais que obras e preços, sinal de execução além do ciclo, mas sem abertura por planta",
    ),
    "local": (
        "Custo Local e Profundidade de Mão de Obra [US$]",
        "Celina reduz custo salarial, mas o mercado de trabalho estreito aumenta o risco de escala e continuidade",
    ),
    "juros": (
        "Housing Starts e Juro Hipotecário [mil, %]",
        "Juros altos reduziram obra nova, mas a receita caiu mais e não permite atribuir toda a perda ao ciclo",
    ),
    "distancia": (
        "Distância à Planta e Demanda Estadual [milhas, mil]",
        "Os maiores mercados ficam perto de Beaumont e Celina, mas distância sozinha não prova a origem da venda",
    ),
}


def ler(nome: str) -> pd.DataFrame:
    return pd.read_csv(DADOS / nome)


def bls_serie(series_id: str, inicio: int, fim: int) -> pd.DataFrame:
    linhas: list[dict[str, object]] = []
    for ano_i in range(inicio, fim + 1, 10):
        ano_f = min(ano_i + 9, fim)
        resposta = requests.post(
            "https://api.bls.gov/publicAPI/v2/timeseries/data/",
            json={"seriesid": [series_id], "startyear": str(ano_i), "endyear": str(ano_f)},
            headers={"User-Agent": "Tigre PE research; contact: local analytical workflow"},
            timeout=30,
        )
        resposta.raise_for_status()
        corpo = resposta.json()
        if corpo.get("status") != "REQUEST_SUCCEEDED":
            raise RuntimeError(f"BLS falhou: {corpo}")
        for item in corpo["Results"]["series"][0]["data"]:
            if item["period"].startswith("M") and item["period"] != "M13":
                linhas.append(
                    {
                        "data": f"{item['year']}-{item['period'][1:]}-01",
                        "ano": int(item["year"]),
                        "mes": int(item["period"][1:]),
                        "valor_indice": float(item["value"]),
                        "unidade": "indice Dez 2003=100",
                        "serie": series_id,
                        "fonte": "US BLS Public Data API",
                        "url": "https://api.bls.gov/publicAPI/v2/timeseries/data/",
                        "data_acesso": ACESSO,
                    }
                )
    return pd.DataFrame(linhas).sort_values(["ano", "mes"])


def haversine_milhas(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    raio = 3958.7613
    f1, f2 = math.radians(lat1), math.radians(lat2)
    df = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * raio * math.asin(math.sqrt(a))


def gerar_distancias() -> pd.DataFrame:
    loc = ler("localizacoes_rede_eua.csv")
    plantas = loc[(loc["tipo"] == "planta") & (loc["status"] == "atual")]
    armazens = loc[(loc["tipo"] == "armazem") & (loc["status"] == "atual")]
    linhas = []
    for _, planta in plantas.iterrows():
        for _, cd in armazens.iterrows():
            linhas.append(
                {
                    "planta": planta["nome"],
                    "armazem": cd["nome"],
                    "distancia_geodesica_milhas": round(
                        haversine_milhas(planta.latitude, planta.longitude, cd.latitude, cd.longitude), 1
                    ),
                    "metodo": "haversine; nao e distancia rodoviaria nem prova de rota comercial",
                    "fonte_coordenadas": "fontes de endereco e geocodificacao OpenStreetMap",
                    "data_acesso": ACESSO,
                }
            )
    saida = pd.DataFrame(linhas)
    saida.to_csv(DADOS / "distancias_planta_armazem.csv", index=False)
    return saida


def gerar_tam_sam_som(ppi_fit: pd.DataFrame) -> pd.DataFrame:
    medias = ppi_fit.groupby("ano")["valor_indice"].mean()
    ppi_total = pd.read_csv(SERIES_V50 / "PCU326122326122.csv")
    ppi_total["ano"] = pd.to_datetime(ppi_total.iloc[:, 0]).dt.year
    ppi_total["valor"] = pd.to_numeric(ppi_total.iloc[:, 1], errors="coerce")
    medias_total = ppi_total.groupby("ano")["valor"].mean()

    tam_2025 = 11.2 * medias_total.loc[2025] / medias_total.loc[2020]
    sam_metodo_1 = 1.386 * medias.loc[2025] / medias.loc[2012]
    mix_fittings_2012 = 1.386 / 9.024
    sam_metodo_2 = 11.2 * mix_fittings_2012 * medias.loc[2025] / medias.loc[2020]
    som_realizado = 102.7 / 1000
    saida = pd.DataFrame(
        [
            {
                "nivel": "TAM",
                "metodo": "receita NAICS 326122 de 2020 atualizada pelo PPI total ate 2025",
                "valor_usd_bilhoes_2025_est": tam_2025,
                "confianca": "media-baixa",
                "limitacao": "atualizacao apenas por preco; inclui tubos e conexoes e nao projeta volume",
            },
            {
                "nivel": "SAM",
                "metodo": "shipments de fittings de 2012 atualizados pelo PPI especifico de conexoes",
                "valor_usd_bilhoes_2025_est": sam_metodo_1,
                "confianca": "media-baixa",
                "limitacao": "base antiga e atualizacao apenas por preco; sem volume ou mudanca de mix",
            },
            {
                "nivel": "SAM",
                "metodo": "receita NAICS 326122 de 2020 vezes mix de fittings de 2012 e PPI especifico",
                "valor_usd_bilhoes_2025_est": sam_metodo_2,
                "confianca": "baixa",
                "limitacao": "combina anos e assume mix constante; serve apenas como triangulacao",
            },
            {
                "nivel": "SOM realizado",
                "metodo": "receita reportada do segmento Tigre USA em 2025",
                "valor_usd_bilhoes_2025_est": som_realizado,
                "confianca": "media",
                "limitacao": "segmento inclui Janesville e Dura e pode incluir exportacoes; nao e share divulgado",
            },
        ]
    )
    saida["fonte"] = (
        "US Census MITR 2012; NIST AMS 100-64 Tabela 2.3 com dados Census 2020; US BLS PPI; DFP Tigre 2025"
    )
    saida["data_acesso"] = ACESSO
    saida.to_csv(DADOS / "tam_sam_som_calculado.csv", index=False)
    return saida


def formatar(fig: go.Figure, titulo: str, subtitulo: str) -> None:
    fig.update_layout(
        title={"text": f"<b>{titulo}</b><br><sup>{subtitulo}</sup>", "x": 0.02, "xanchor": "left"},
        font={"family": "Arial", "size": 13, "color": "#17212B"},
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin={"l": 45, "r": 30, "t": 100, "b": 55},
        legend={"orientation": "h", "y": -0.08, "x": 0.02},
    )


def salvar(fig: go.Figure, stem: str) -> None:
    fig.write_html(MAPAS / f"{stem}.html", include_plotlyjs="cdn")
    fig.write_image(MAPAS / f"{stem}.png", width=1400, height=800, scale=1.5)


def mapa_rede() -> None:
    df = ler("localizacoes_rede_eua.csv")
    cores = {"planta": VERMELHO, "armazem": AZUL}
    simbolos = {"atual": "circle", "historico_2021": "circle-open"}
    fig = go.Figure()
    for (tipo, status), grupo in df.groupby(["tipo", "status"]):
        nome_status = "atual" if status == "atual" else "histórico em 2021"
        fig.add_trace(
            go.Scattergeo(
                lon=grupo.longitude,
                lat=grupo.latitude,
                text=grupo.nome + "<br>" + grupo.produto_ou_funcao,
                mode="markers+text" if tipo == "planta" else "markers",
                textposition="top center",
                marker={"size": 15 if tipo == "planta" else 9, "color": cores[tipo], "symbol": simbolos[status]},
                name=f"{tipo.capitalize()} {nome_status}",
                hovertemplate="%{text}<extra></extra>",
            )
        )
    fig.update_geos(scope="usa", projection_type="albers usa", showland=True, landcolor="#F2F4F7")
    formatar(fig, *TITULOS["rede"])
    salvar(fig, "01_rede_industrial_logistica")


def mapa_demanda() -> None:
    df = ler("demanda_estados_2025.csv")
    fig = px.choropleth(
        df,
        locations="sigla",
        locationmode="USA-states",
        color="licencas_habitacionais_2025",
        scope="usa",
        color_continuous_scale=["#E8F1F5", "#0B3C5D"],
        labels={"licencas_habitacionais_2025": "Licenças"},
        hover_name="estado",
    )
    plantas = ler("plantas_tigre_eua.csv")
    fig.add_trace(
        go.Scattergeo(
            lon=plantas.longitude,
            lat=plantas.latitude,
            text=plantas.planta,
            mode="markers+text",
            textposition="top center",
            marker={"size": 14, "color": LARANJA, "line": {"color": "white", "width": 1.5}},
            name="Plantas Tigre",
            hovertemplate="%{text}<extra></extra>",
        )
    )
    fig.update_layout(coloraxis_colorbar={"title": "unidades"})
    formatar(fig, *TITULOS["demanda"])
    salvar(fig, "02_demanda_estadual_licencas")


def grafico_ciclo(ppi_fit: pd.DataFrame) -> pd.DataFrame:
    receita = ler("tigre_eua_financeiro.csv")
    houst = pd.read_csv(SERIES_V50 / "HOUST.csv")
    houst["ano"] = pd.to_datetime(houst.iloc[:, 0]).dt.year
    houst["valor"] = pd.to_numeric(houst.iloc[:, 1], errors="coerce")
    starts = houst.groupby("ano")["valor"].mean()
    ppi = ppi_fit.groupby("ano")["valor_indice"].mean()
    anos = [2022, 2023, 2024, 2025]
    base = pd.DataFrame(
        {
            "ano": anos,
            "receita_usd_milhoes": receita.set_index("ano").loc[anos, "receita_usd_milhoes"].values,
            "housing_starts_mil_saar": starts.loc[anos].values,
            "ppi_fittings": ppi.loc[anos].values,
        }
    )
    for coluna in ["receita_usd_milhoes", "housing_starts_mil_saar", "ppi_fittings"]:
        base[f"{coluna}_indice_2022"] = base[coluna] / base.loc[0, coluna] * 100
    base["fonte"] = "DFP Tigre; US Census via FRED HOUST; US BLS PPI PCU3261223261223"
    base["data_acesso"] = ACESSO
    base.to_csv(DADOS / "ciclo_execucao_2022_2025.csv", index=False)

    fig = go.Figure()
    rotulos = {
        "receita_usd_milhoes_indice_2022": "Receita Tigre USA em US$",
        "housing_starts_mil_saar_indice_2022": "Housing starts",
        "ppi_fittings_indice_2022": "PPI de conexões",
    }
    cores = [VERMELHO, AZUL, VERDE]
    for (coluna, rotulo), cor in zip(rotulos.items(), cores):
        fig.add_trace(go.Scatter(x=base.ano, y=base[coluna], mode="lines+markers", name=rotulo, line={"width": 3, "color": cor}))
    fig.add_hline(y=100, line_dash="dot", line_color=CINZA)
    fig.update_xaxes(dtick=1, title="Ano")
    fig.update_yaxes(title="Índice 2022 = 100")
    formatar(fig, *TITULOS["ciclo"])
    salvar(fig, "03_ciclo_preco_receita")
    return base


def grafico_local() -> None:
    df = ler("perfil_local_plantas.csv")
    fig = px.scatter(
        df,
        x="salario_semanal_medio_usd",
        y="emprego_condado",
        size="populacao_referencia",
        color="planta",
        text="planta",
        log_y=True,
        color_discrete_sequence=[AZUL, LARANJA, VERDE],
        hover_data=["renda_domiciliar_mediana_usd", "crescimento_desde_2020_pct", "leitura"],
    )
    fig.update_traces(textposition="top center", marker={"line": {"color": "white", "width": 1.5}})
    fig.update_xaxes(title="Salário semanal médio do condado [US$]", tickprefix="$", showgrid=True, gridcolor="#E6E9ED")
    fig.update_yaxes(title="Empregos no condado [escala log]", showgrid=True, gridcolor="#E6E9ED")
    formatar(fig, *TITULOS["local"])
    salvar(fig, "04_custo_profundidade_mao_de_obra")


def grafico_housing_juros() -> pd.DataFrame:
    houst = pd.read_csv(SERIES_V50 / "HOUST.csv")
    mortgage = pd.read_csv(SERIES_V50 / "MORTGAGE30US.csv")
    houst = houst.rename(columns={houst.columns[0]: "data", houst.columns[1]: "housing_starts_mil_saar"})
    mortgage = mortgage.rename(columns={mortgage.columns[0]: "data", mortgage.columns[1]: "juro_hipotecario_30a_pct"})
    houst["data"] = pd.to_datetime(houst["data"])
    mortgage["data"] = pd.to_datetime(mortgage["data"])
    houst["housing_starts_mil_saar"] = pd.to_numeric(houst["housing_starts_mil_saar"], errors="coerce")
    mortgage["juro_hipotecario_30a_pct"] = pd.to_numeric(mortgage["juro_hipotecario_30a_pct"], errors="coerce")
    houst_m = houst.set_index("data").resample("MS").mean(numeric_only=True)
    mortgage_m = mortgage.set_index("data").resample("MS").mean(numeric_only=True)
    base = houst_m.join(mortgage_m, how="inner").loc["2020-01-01":"2026-08-01"].reset_index()
    base["fonte"] = "US Census HOUST e Freddie Mac MORTGAGE30US via FRED"
    base["data_acesso"] = ACESSO
    base.to_csv(DADOS / "housing_juros_mensal.csv", index=False)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=base.data, y=base.housing_starts_mil_saar, name="Housing starts", line={"color": AZUL, "width": 2.5}))
    fig.add_trace(go.Scatter(x=base.data, y=base.juro_hipotecario_30a_pct, name="Juro hipotecário", yaxis="y2", line={"color": LARANJA, "width": 2.5}))
    fig.update_layout(
        yaxis={"title": "Housing starts [mil SAAR]", "gridcolor": "#E6E9ED"},
        yaxis2={"title": "Juro hipotecário de 30 anos [%]", "overlaying": "y", "side": "right", "showgrid": False},
    )
    formatar(fig, *TITULOS["juros"])
    salvar(fig, "05_housing_starts_juros")
    return base


def grafico_distancia_demanda() -> pd.DataFrame:
    demanda = ler("demanda_estados_2025.csv")
    plantas = ler("plantas_tigre_eua.csv")
    linhas = []
    for _, estado in demanda.iterrows():
        distancias = []
        for _, planta in plantas.iterrows():
            distancias.append((planta.planta, haversine_milhas(estado.latitude_centroide, estado.longitude_centroide, planta.latitude, planta.longitude)))
        planta_proxima, distancia = min(distancias, key=lambda item: item[1])
        linhas.append(
            {
                "estado": estado.estado,
                "sigla": estado.sigla,
                "licencas_habitacionais_2025": estado.licencas_habitacionais_2025,
                "planta_mais_proxima": planta_proxima,
                "distancia_geodesica_milhas": round(distancia, 1),
                "metodo": "centroide estadual ate a planta; nao e rota rodoviaria nem prova de venda",
                "fonte": "US Census BPS 2025 e coordenadas das plantas",
                "data_acesso": ACESSO,
            }
        )
    base = pd.DataFrame(linhas)
    base.to_csv(DADOS / "distancia_demanda_top10_estados.csv", index=False)
    fig = px.scatter(
        base,
        x="distancia_geodesica_milhas",
        y="licencas_habitacionais_2025",
        color="planta_mais_proxima",
        text="sigla",
        color_discrete_sequence=[AZUL, LARANJA, VERDE],
        hover_name="estado",
        labels={"planta_mais_proxima": "Planta mais próxima"},
    )
    fig.update_traces(textposition="top center", marker={"size": 13})
    fig.update_xaxes(title="Distância geodésica até a planta mais próxima [milhas]", gridcolor="#E6E9ED")
    fig.update_yaxes(title="Licenças habitacionais em 2025 [unidades]", gridcolor="#E6E9ED")
    formatar(fig, *TITULOS["distancia"])
    salvar(fig, "06_distancia_demanda_estadual")
    return base


def validar(ppi_fit: pd.DataFrame, tam: pd.DataFrame, ciclo: pd.DataFrame) -> dict[str, object]:
    plantas = ler("plantas_tigre_eua.csv")
    loc = ler("localizacoes_rede_eua.csv")
    ppa = ler("dura_preco_ppa.csv")
    erros: list[str] = []
    avisos: list[str] = []

    if len(plantas) != 3:
        erros.append("A base deve conter exatamente três plantas")
    if (plantas.origem == "Dura adquirida").sum() != 2:
        erros.append("Somente Beaumont e Celina podem estar marcadas como originadas da Dura")
    if loc.id.duplicated().any():
        erros.append("Há IDs duplicados na rede")
    if not loc.latitude.between(18, 72).all() or not loc.longitude.between(-180, -60).all():
        erros.append("Coordenada fora da faixa dos EUA")
    identificaveis = ppa.loc[ppa.classificacao == "ativo liquido identificavel", "valor_brl_milhoes"].sum()
    goodwill = ppa.loc[ppa.item == "Goodwill", "valor_brl_milhoes"].iloc[0]
    preco = ppa.loc[ppa.item == "Preco total", "valor_brl_milhoes"].iloc[0]
    caixa = ppa.loc[ppa.item == "Caixa pago", "valor_brl_milhoes"].iloc[0]
    ajuste = ppa.loc[ppa.item == "Ajuste de preco", "valor_brl_milhoes"].iloc[0]
    if abs(identificaveis + goodwill - preco) > 0.001:
        erros.append("PPA não soma ao preço total")
    if abs(caixa + ajuste - preco) > 0.001:
        erros.append("Caixa pago mais ajuste não soma ao preço total")
    if len(ppi_fit) < 150 or ppi_fit.valor_indice.isna().any():
        erros.append("Série BLS incompleta")
    if ciclo.ano.duplicated().any():
        erros.append("Série ciclo tem anos duplicados")
    if tam.valor_usd_bilhoes_2025_est.le(0).any():
        erros.append("TAM/SAM/SOM não pode ter valor não positivo")
    for chave, (titulo, subtitulo) in TITULOS.items():
        if len(titulo) > 58:
            erros.append(f"Título {chave} acima de 58 caracteres")
        if not 90 <= len(subtitulo) <= 105:
            erros.append(f"Subtítulo {chave} fora de 90 a 105 caracteres: {len(subtitulo)}")
    if plantas.capacidade.str.contains("A PRODUZIR", na=False).sum() != 3:
        avisos.append("Capacidade não está bloqueada em todas as plantas")

    resultado = {
        "status": "ok" if not erros else "falha",
        "erros": erros,
        "avisos": avisos,
        "checks": {
            "plantas": len(plantas),
            "plantas_dura": int((plantas.origem == "Dura adquirida").sum()),
            "locais_rede": len(loc),
            "ppa_identificaveis_brl_milhoes": round(float(identificaveis), 3),
            "ppa_goodwill_brl_milhoes": round(float(goodwill), 3),
            "ppa_preco_brl_milhoes": round(float(preco), 3),
            "sam_metodo_1_usd_bilhoes": round(float(tam.iloc[1].valor_usd_bilhoes_2025_est), 3),
            "sam_metodo_2_usd_bilhoes": round(float(tam.iloc[2].valor_usd_bilhoes_2025_est), 3),
        },
        "data_execucao": ACESSO,
    }
    (DADOS / "validacao_prompt1.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    if erros:
        raise AssertionError("; ".join(erros))
    return resultado


def main() -> None:
    DADOS.mkdir(parents=True, exist_ok=True)
    MAPAS.mkdir(parents=True, exist_ok=True)
    ppi_fit = bls_serie("PCU3261223261223", 2012, 2026)
    ppi_fit.to_csv(DADOS / "ppi_conexoes_bls.csv", index=False)
    gerar_distancias()
    tam = gerar_tam_sam_som(ppi_fit)
    ciclo = grafico_ciclo(ppi_fit)
    mapa_rede()
    mapa_demanda()
    grafico_local()
    grafico_housing_juros()
    grafico_distancia_demanda()
    resultado = validar(ppi_fit, tam, ciclo)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
