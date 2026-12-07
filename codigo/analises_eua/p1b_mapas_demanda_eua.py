"""Mapas P1b da tese EUA: demanda, funding, canal e cobertura de estoques.

Cada visual responde a uma pergunta de decisão e mantém proxies separadas:
obra nova, canal varejista de materiais e infraestrutura de água não são somados
como se fossem o mesmo mercado.
"""
from __future__ import annotations

import io
import re
import urllib3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "teses_finais" / "EUA" / "dados"
MAPAS = RAIZ / "teses_finais" / "EUA" / "mapas"
ACESSO = "2026-10-20"
AZUL = "#0B3C5D"
LARANJA = "#D97706"
VERDE = "#14866D"
VERMELHO = "#B42318"
CINZA = "#8A94A3"

SIGLAS = {
    "Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA",
    "Colorado":"CO","Connecticut":"CT","Delaware":"DE","District of Columbia":"DC",
    "Florida":"FL","Georgia":"GA","Hawaii":"HI","Idaho":"ID","Illinois":"IL",
    "Indiana":"IN","Iowa":"IA","Kansas":"KS","Kentucky":"KY","Louisiana":"LA",
    "Maine":"ME","Maryland":"MD","Massachusetts":"MA","Michigan":"MI","Minnesota":"MN",
    "Mississippi":"MS","Missouri":"MO","Montana":"MT","Nebraska":"NE","Nevada":"NV",
    "New Hampshire":"NH","New Jersey":"NJ","New Mexico":"NM","New York":"NY",
    "North Carolina":"NC","North Dakota":"ND","Ohio":"OH","Oklahoma":"OK","Oregon":"OR",
    "Pennsylvania":"PA","Rhode Island":"RI","South Carolina":"SC","South Dakota":"SD",
    "Tennessee":"TN","Texas":"TX","Utah":"UT","Vermont":"VT","Virginia":"VA",
    "Washington":"WA","West Virginia":"WV","Wisconsin":"WI","Wyoming":"WY",
}

# Centroides estaduais: coordenada de referência para distância geodésica, não rota.
CENTROIDES = {
    "AL":(32.8,-86.8),"AK":(64.2,-149.5),"AZ":(34.3,-111.7),"AR":(34.8,-92.2),"CA":(37.2,-119.5),
    "CO":(39.0,-105.5),"CT":(41.6,-72.7),"DE":(39.0,-75.5),"DC":(38.9,-77.0),"FL":(28.1,-81.6),
    "GA":(32.7,-83.3),"HI":(20.8,-156.3),"ID":(44.4,-114.6),"IL":(40.0,-89.2),"IN":(39.9,-86.3),
    "IA":(42.0,-93.5),"KS":(38.5,-98.4),"KY":(37.5,-85.3),"LA":(31.1,-91.9),"ME":(45.3,-69.0),
    "MD":(39.0,-76.7),"MA":(42.3,-71.8),"MI":(44.3,-85.4),"MN":(46.3,-94.3),"MS":(32.7,-89.7),
    "MO":(38.5,-92.5),"MT":(47.0,-109.6),"NE":(41.5,-99.8),"NV":(39.3,-116.6),"NH":(43.7,-71.6),
    "NJ":(40.1,-74.7),"NM":(34.5,-106.0),"NY":(42.9,-75.5),"NC":(35.5,-79.4),"ND":(47.5,-100.5),
    "OH":(40.3,-82.8),"OK":(35.6,-97.5),"OR":(44.0,-120.5),"PA":(40.9,-77.8),"RI":(41.7,-71.5),
    "SC":(33.8,-80.9),"SD":(44.4,-100.2),"TN":(35.8,-86.4),"TX":(31.0,-100.0),"UT":(39.3,-111.7),
    "VT":(44.0,-72.7),"VA":(37.5,-79.5),"WA":(47.4,-120.7),"WV":(38.6,-80.6),"WI":(44.5,-89.5),"WY":(43.0,-107.6),
}


def get(url: str) -> bytes:
    r = requests.get(url, timeout=90, verify=False)
    r.raise_for_status()
    return r.content


def download_bps() -> pd.DataFrame:
    raw = get("https://www.census.gov/construction/bps/xls/stateannual_202599.xls")
    table = pd.read_excel(io.BytesIO(raw), sheet_name="State Units Ann", header=None)
    rows = []
    for _, row in table.iterrows():
        name = str(row.iloc[0]).strip()
        if name in SIGLAS:
            rows.append({"estado": name, "sigla": SIGLAS[name], "licencas_habitacionais_2025": int(row.iloc[1])})
    out = pd.DataFrame(rows)
    out["fonte"] = "US Census Building Permits Survey, stateannual_202599.xls"
    out["data_acesso"] = ACESSO
    out.to_csv(DADOS / "permissoes_estaduais_2025_census.csv", index=False)
    return out


def download_dwin() -> pd.DataFrame:
    raw = get("https://www.epa.gov/system/files/other-files/2023-09/7th%20DWINSA%20Total%20Need.xlsx")
    table = pd.read_excel(io.BytesIO(raw), sheet_name="Needs by Category", header=None)
    rows = []
    for _, row in table.iloc[3:].iterrows():
        name = str(row.iloc[0]).strip()
        if name in SIGLAS:
            rows.append({
                "estado": name,
                "sigla": SIGLAS[name],
                "need_distribuicao_transmissao_usd_mi_2021": float(row.iloc[1]) / 1_000_000,
                "need_tratamento_usd_mi_2021": float(row.iloc[2]) / 1_000_000,
                "need_armazenamento_usd_mi_2021": float(row.iloc[3]) / 1_000_000,
                "need_fonte_usd_mi_2021": float(row.iloc[4]) / 1_000_000,
                "need_outros_usd_mi_2021": float(row.iloc[5]) / 1_000_000,
                "need_agua_total_usd_mi_2021": float(row.iloc[6]) / 1_000_000,
            })
    out = pd.DataFrame(rows)
    out["fonte"] = "US EPA, 7th DWINSA Total Need, Needs by Category"
    out["data_acesso"] = ACESSO
    out.to_csv(DADOS / "necessidade_agua_estados_epa.csv", index=False)
    return out


def download_srf() -> pd.DataFrame:
    raw = get("https://www.epa.gov/system/files/documents/2025-05/fy2025-srf-allotment-tables_0.pdf")
    pdf = MAPAS / "_tmp_epa25.pdf"
    txt = MAPAS / "_tmp_epa25.txt"
    pdf.write_bytes(raw)
    import subprocess
    subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=True)
    lines = txt.read_text(encoding="utf-8", errors="ignore").splitlines()[:65]
    rows = []
    pat = re.compile(r"^\s*([A-Za-z ]+?)\s+\$([\d,]+)\s+\$([\d,]+)\s+\$([\d,]+)\s+\$([\d,]+)\s*$")
    for line in lines:
        m = pat.match(line)
        if m and m.group(1).strip() in SIGLAS:
            rows.append({
                "estado": m.group(1).strip(), "sigla": SIGLAS[m.group(1).strip()],
                "dwsrf_base_usd_mi": int(m.group(2).replace(",", "")) / 1e6,
                "dwsrf_iija_general_usd_mi": int(m.group(3).replace(",", "")) / 1e6,
                "dwsrf_iija_emergentes_usd_mi": int(m.group(4).replace(",", "")) / 1e6,
                "dwsrf_total_fy25_usd_mi": int(m.group(5).replace(",", "")) / 1e6,
            })
    out = pd.DataFrame(rows)
    out["fonte"] = "US EPA, FY 2025 SRF Allotment Tables, Attachment A"
    out["data_acesso"] = ACESSO
    out.to_csv(DADOS / "funding_agua_estados_epa_fy25.csv", index=False)
    pdf.unlink(missing_ok=True)
    txt.unlink(missing_ok=True)
    return out


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 3958.7613
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return float(2 * r * np.arcsin(np.sqrt(a)))


def base() -> pd.DataFrame:
    bps = download_bps()
    dwin = download_dwin()
    srf = download_srf()
    sales = pd.read_csv(DADOS / "vendas_materiais_estado_2022_census.csv")
    sales = sales.rename(columns={
        "Geographic Area Name (NAME)": "estado",
        "Sales, value of shipments, or revenue ($1,000) (RCPTOT)": "vendas_materiais_usd_mi_2022",
        "Number of firms (FIRM)": "firmas_materiais",
        "Number of establishments (ESTAB)": "estabelecimentos_materiais",
    })[["estado", "vendas_materiais_usd_mi_2022", "firmas_materiais", "estabelecimentos_materiais"]]
    for c in ["vendas_materiais_usd_mi_2022", "firmas_materiais", "estabelecimentos_materiais"]:
        sales[c] = sales[c].astype(str).str.replace(",", "", regex=False).astype(float)
    # RCPTOT está em US$ mil; as demais contagens não devem ser escaladas.
    sales["vendas_materiais_usd_mi_2022"] = sales["vendas_materiais_usd_mi_2022"] / 1_000
    out = bps.merge(dwin, on=["estado", "sigla"]).merge(srf, on=["estado", "sigla"]).merge(sales, on="estado")
    out["latitude"] = out.sigla.map(lambda x: CENTROIDES[x][0])
    out["longitude"] = out.sigla.map(lambda x: CENTROIDES[x][1])
    out["distancia_estoque_milhas"] = out.apply(lambda r: min(haversine(r.latitude, r.longitude, x.latitude, x.longitude) for x in estoques()), axis=1)
    out["estoque_mais_proximo"] = out.apply(lambda r: min(estoques(), key=lambda x: haversine(r.latitude, r.longitude, x.latitude, x.longitude)).nome, axis=1)
    out["share_vendas_materiais_pct"] = out.vendas_materiais_usd_mi_2022 / out.vendas_materiais_usd_mi_2022.sum() * 100
    out["fonte"] = "Census BPS 2025; Census Economic Census 2022 NAICS 4441; EPA 7th DWINSA; EPA FY25 SRF"
    out["data_acesso"] = ACESSO
    out.to_csv(DADOS / "base_mapas_demanda_eua.csv", index=False)
    return out


def estoques() -> list[object]:
    loc = pd.read_csv(DADOS / "localizacoes_rede_eua.csv")
    return [type("Local", (), {"nome": r.nome, "latitude": r.latitude, "longitude": r.longitude}) for _, r in loc[(loc.tipo == "armazem") & (loc.status == "atual")].iterrows()]


def layout(fig: go.Figure, titulo: str, subtitulo: str) -> None:
    fig.update_layout(title={"text": f"<b>{titulo}</b><br><sup>{subtitulo}</sup>", "x": .02, "xanchor": "left"},
                      font={"family": "Arial", "size": 12, "color": "#17212B"}, paper_bgcolor="white", plot_bgcolor="white",
                      margin={"l": 40, "r": 30, "t": 105, "b": 60}, legend={"orientation": "h", "y": -.08, "x": .02})


def save(fig: go.Figure, stem: str) -> None:
    fig.write_html(MAPAS / f"{stem}.html", include_plotlyjs="cdn")
    fig.write_image(MAPAS / f"{stem}.png", width=1500, height=850, scale=1.4)


def mapa_funding(df: pd.DataFrame) -> None:
    fig = px.scatter(df, x="need_agua_total_usd_mi_2021", y="dwsrf_total_fy25_usd_mi", size="vendas_materiais_usd_mi_2022", color="estoque_mais_proximo", text="sigla",
                     hover_name="estado", labels={"need_agua_total_usd_mi_2021":"Necessidade de água em 20 anos [US$ mi, jan 2021]", "dwsrf_total_fy25_usd_mi":"DWSRF FY25 [US$ mi]", "vendas_materiais_usd_mi_2022":"Vendas materiais [US$ mi]"},
                     color_discrete_sequence=[AZUL, LARANJA, VERDE, VERMELHO, CINZA, "#7C3AED"])
    fig.update_traces(textposition="top center", marker={"line":{"color":"white","width":1}})
    fig.add_hline(y=df.dwsrf_total_fy25_usd_mi.sum()/df.need_agua_total_usd_mi_2021.sum()*df.need_agua_total_usd_mi_2021.mean(), line_dash="dot", line_color=CINZA, annotation_text="funding não é cobertura da necessidade")
    layout(fig, "Necessidade de Água e Funding Estadual [US$ mi]", "Os estados maiores concentram necessidade e canal, mas o funding anual não cobre o déficit de infraestrutura")
    save(fig, "07_demanda_vs_funding_agua")


def mapa_canal(df: pd.DataFrame) -> None:
    fig = px.choropleth(df, locations="sigla", locationmode="USA-states", color="vendas_materiais_usd_mi_2022", scope="usa",
                        color_continuous_scale=[[0,"#E8F1F5"],[.5,"#6B9FBA"],[1,AZUL]], hover_name="estado",
                        labels={"vendas_materiais_usd_mi_2022":"Vendas de materiais [US$ mi]"})
    fig.add_trace(go.Scattergeo(lon=df.longitude, lat=df.latitude, text=df.sigla, mode="text", textfont={"color":VERMELHO,"size":9}, name="Estado"))
    fig.update_layout(coloraxis_colorbar={"title":"US$ mi"})
    layout(fig, "Compras no Canal de Materiais de Construção [US$ mi]", "A concentração do canal é maior no Sul e Sudeste dos EUA, onde o estoque precisa ganhar densidade")
    save(fig, "08_concentracao_compras_materiais")


def mapa_tipos(df: pd.DataFrame) -> None:
    campos = [("licencas_habitacionais_2025","Obra nova"),("need_agua_total_usd_mi_2021","Água e saneamento"),("vendas_materiais_usd_mi_2022","Canal de materiais")]
    fig = go.Figure()
    for i,(col,nome) in enumerate(campos,1):
        x = df[col].rank(pct=True) * 100
        fig.add_trace(go.Choropleth(locations=df.sigla, z=x, locationmode="USA-states", geo=f"geo{i}", colorscale=[[0,"#F2F4F7"],[.5,"#8DB6C9"],[1,AZUL]], zmin=0,zmax=100, showscale=i==3, colorbar={"title":"percentil"} if i==3 else None, name=nome, text=df.estado, hovertemplate="%{text}<br>percentil=%{z:.0f}<extra>"+nome+"</extra>"))
    for i in range(1,4):
        key="geo" if i==1 else f"geo{i}"
        fig.update_layout(**{key:{"scope":"usa","domain":{"x":[(i-1)/3+0.01,i/3-0.01],"y":[0,1]},"showland":True,"landcolor":"#F2F4F7","subunitcolor":"white"}})
    layout(fig, "Três Tipos de Demanda por Estado [percentil]", "Obra nova, água e canal varejista formam bolsões diferentes e não devem ser tratados como um único mercado")
    save(fig, "09_tipos_de_demanda_estadual")


def mapa_estoque(df: pd.DataFrame) -> None:
    fig = px.scatter(df, x="distancia_estoque_milhas", y="vendas_materiais_usd_mi_2022", size="licencas_habitacionais_2025", color="estoque_mais_proximo", text="sigla", hover_name="estado",
                     labels={"distancia_estoque_milhas":"Distância geodésica ao estoque mais próximo [milhas]","vendas_materiais_usd_mi_2022":"Vendas de materiais [US$ mi]","licencas_habitacionais_2025":"Licenças [unidades]"},
                     color_discrete_sequence=[AZUL,LARANJA,VERDE,VERMELHO,CINZA,"#7C3AED"])
    fig.update_traces(textposition="top center", marker={"line":{"color":"white","width":1}})
    layout(fig, "Demanda do Canal e Distância ao Estoque [US$ mi, milhas]", "Os estados mais relevantes para o canal não são necessariamente os mais próximos dos seis estoques atuais")
    save(fig, "10_distancia_estoque_vs_compras")


def mapa_distancia(df: pd.DataFrame) -> None:
    fig = px.choropleth(df, locations="sigla", locationmode="USA-states", color="distancia_estoque_milhas", scope="usa",
                        color_continuous_scale=[[0,"#E8F1F5"],[.5,"#6B9FBA"],[1,VERMELHO]], hover_name="estado",
                        labels={"distancia_estoque_milhas":"Distância ao estoque [milhas]"})
    loc = pd.read_csv(DADOS / "localizacoes_rede_eua.csv")
    loc = loc[(loc.tipo == "armazem") & (loc.status == "atual")]
    fig.add_trace(go.Scattergeo(lon=loc.longitude, lat=loc.latitude, text=loc.nome, mode="markers+text",
                                textposition="top center", marker={"size":10,"color":AZUL,"line":{"color":"white","width":1}}, name="Estoques atuais"))
    fig.update_layout(coloraxis_colorbar={"title":"milhas"})
    layout(fig, "Distância aos Estoques Regionais [milhas]", "A cobertura atual deixa bolsões de demanda material a mais de mil milhas do estoque mais próximo")
    save(fig, "12_mapa_distancia_estoques")


def mapa_cobertura_agua(df: pd.DataFrame) -> None:
    x = df.copy()
    x["funding_fy25_sobre_need_20a_pct"] = x.dwsrf_total_fy25_usd_mi / x.need_agua_total_usd_mi_2021 * 100
    x.to_csv(DADOS / "funding_sobre_necessidade_agua.csv", index=False)
    fig = px.choropleth(x, locations="sigla", locationmode="USA-states", color="funding_fy25_sobre_need_20a_pct", scope="usa",
                        color_continuous_scale=[[0,"#0B3C5D"],[.5,"#8DB6C9"],[1,"#F4B183"]], hover_name="estado",
                        labels={"funding_fy25_sobre_need_20a_pct":"Funding FY25 / necessidade 20 anos [%]"})
    fig.update_layout(coloraxis_colorbar={"title":"%"})
    layout(fig, "Funding de Água sobre Necessidade de 20 Anos [%]", "O funding anual é uma fração pequena da necessidade projetada e não deve ser lido como demanda já contratada")
    save(fig, "13_mapa_funding_sobre_necessidade_agua")


def pareto(df: pd.DataFrame) -> None:
    x=df.sort_values("vendas_materiais_usd_mi_2022",ascending=False).reset_index(drop=True)
    x["acumulado_pct"]=x.vendas_materiais_usd_mi_2022.cumsum()/x.vendas_materiais_usd_mi_2022.sum()*100
    fig=go.Figure()
    fig.add_trace(go.Bar(x=x.sigla,y=x.vendas_materiais_usd_mi_2022,name="Vendas de materiais",marker_color=AZUL))
    fig.add_trace(go.Scatter(x=x.sigla,y=x.acumulado_pct,name="Concentração acumulada",yaxis="y2",mode="lines+markers",line={"color":LARANJA,"width":3}))
    fig.update_layout(yaxis={"title":"Vendas [US$ mi]"},yaxis2={"title":"Participação acumulada [%]","overlaying":"y","side":"right","range":[0,105]},xaxis={"title":"Estado","tickangle":-45})
    layout(fig,"Concentração do Canal de Materiais [US$ mi]","Poucos estados concentram o canal e tornam a densidade regional mais importante que presença nacional")
    save(fig,"11_pareto_compras_materiais")


def main() -> None:
    DADOS.mkdir(parents=True, exist_ok=True); MAPAS.mkdir(parents=True, exist_ok=True)
    df=base()
    mapa_funding(df); mapa_canal(df); mapa_tipos(df); mapa_estoque(df); mapa_distancia(df); mapa_cobertura_agua(df); pareto(df)
    print(df.sort_values("vendas_materiais_usd_mi_2022",ascending=False)[["estado","vendas_materiais_usd_mi_2022","licencas_habitacionais_2025","dwsrf_total_fy25_usd_mi","distancia_estoque_milhas"]].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
