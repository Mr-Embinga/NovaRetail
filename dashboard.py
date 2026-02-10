"""
NovaRetail – Dashboard Marketing Octobre 2025
Lancer : streamlit run dashboard.py --server.headless true
"""

import streamlit as st
import pandas as pd
import json
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import os

st.set_page_config(page_title="NovaRetail – Marketing Oct. 2025", page_icon="📊", layout="wide")

# ── Données ────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

PAL = {"Emailing": "#1B5E9F", "Google Ads": "#E8710A", "LinkedIn Ads": "#2E8B57"}
STATUS_PAL = {"MQL": "#FBC02D", "SQL": "#1E88E5", "Client": "#43A047"}

@st.cache_data
def load():
    leads = pd.read_csv(os.path.join(DATA, "leads_novaretail.csv"))
    leads["date"] = pd.to_datetime(leads["date"])
    leads = leads[(leads["date"].dt.year == 2025) & (leads["date"].dt.month == 10)]

    with open(os.path.join(DATA, "campaign_novaretail.json"), encoding="utf-8") as f:
        camps = pd.DataFrame(json.load(f))

    crm = pd.read_excel(os.path.join(DATA, "crm_novaretail.xlsx"))
    df = leads.merge(crm, on="lead_id", how="inner").merge(camps, on="channel", how="left")

    camps["CTR"] = camps["clicks"] / camps["impressions"]
    camps["taux_conv"] = camps["conversions"] / camps["clicks"]
    camps["CPL"] = camps["cost"] / camps["conversions"]
    return camps, df

camps, df = load()
tot = camps[["cost", "impressions", "clicks", "conversions"]].sum()

# ── Header ─────────────────────────────────────────────────────────────
st.title("NovaRetail – Performance Marketing")
st.caption("Octobre 2025 · Campagnes B2B SaaS · Emailing, Google Ads, LinkedIn Ads")
st.divider()

# ── KPI ────────────────────────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
c1.metric("CTR global", f"{tot['clicks']/tot['impressions']:.2%}")
c2.metric("Taux de conversion", f"{tot['conversions']/tot['clicks']:.2%}")
c3.metric("CPL moyen", f"{tot['cost']/tot['conversions']:.2f} €")
c4.metric("Conversions totales", f"{int(tot['conversions'])}")
st.divider()

# ── Ligne 1 : KPI par canal + Heatmap ─────────────────────────────────
left, right = st.columns(2)

with left:
    st.subheader("Performance par canal")

    kpi_data = []
    for _, r in camps.iterrows():
        kpi_data.append({"Canal": r["channel"], "Indicateur": "CTR (%)", "Valeur": round(r["CTR"] * 100, 2)})
        kpi_data.append({"Canal": r["channel"], "Indicateur": "Taux conv. (%)", "Valeur": round(r["taux_conv"] * 100, 2)})
        kpi_data.append({"Canal": r["channel"], "Indicateur": "CPL (€)", "Valeur": round(r["CPL"], 2)})
    kpi_df = pd.DataFrame(kpi_data)

    fig_kpi = px.bar(
        kpi_df, x="Valeur", y="Canal", color="Canal",
        facet_col="Indicateur", orientation="h",
        color_discrete_map=PAL, text="Valeur",
    )
    fig_kpi.update_traces(textposition="outside", textfont_size=11)
    fig_kpi.update_layout(
        height=350, showlegend=False, margin=dict(t=40, b=20),
    )
    fig_kpi.for_each_xaxis(lambda x: x.update(title=""))
    fig_kpi.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    st.plotly_chart(fig_kpi, use_container_width=True)

with right:
    st.subheader("Rôle de chaque canal dans le funnel")

    ct = pd.crosstab(df["channel"], df["status"])[["MQL", "SQL", "Client"]]
    ct = ct.reindex(["Emailing", "Google Ads", "LinkedIn Ads"])

    fig_heat = go.Figure(data=go.Heatmap(
        z=ct.values, x=ct.columns.tolist(), y=ct.index.tolist(),
        colorscale="YlGnBu", text=ct.values, texttemplate="%{text}",
        textfont=dict(size=18, color="white"),
        hovertemplate="Canal: %{y}<br>Statut: %{x}<br>Leads: %{z}<extra></extra>",
    ))
    fig_heat.update_layout(
        height=350, margin=dict(t=40, b=20),
        xaxis_title="Étape du funnel", yaxis=dict(autorange="reversed"),
    )
    st.plotly_chart(fig_heat, use_container_width=True)

st.divider()

# ── Ligne 2 : Efficacité + Profil de conversion ───────────────────────
left2, right2 = st.columns(2)

with left2:
    st.subheader("Efficacité : coût vs conversion")

    fig_scatter = px.scatter(
        camps, x="CPL", y=camps["taux_conv"] * 100,
        size="cost", color="channel",
        color_discrete_map=PAL,
        text="channel",
        labels={"CPL": "Coût par lead – CPL (€)", "y": "Taux de conversion (%)", "cost": "Budget (€)", "channel": "Canal"},
        size_max=50,
    )
    fig_scatter.update_traces(
        textposition="top center", textfont_size=11,
        hovertemplate="<b>%{text}</b><br>CPL: %{x:.1f}€<br>Tx conv: %{y:.2f}%<br>Budget: %{marker.size}€<extra></extra>",
    )
    fig_scatter.update_layout(
        height=420, showlegend=False, margin=dict(t=20, b=20),
        xaxis=dict(range=[0, 50]), yaxis=dict(range=[7.5, 9.5]),
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

with right2:
    st.subheader("Funnel par taille d'entreprise")

    size_order = ["1-10", "10-50", "50-100", "100-500"]
    ct_s = pd.crosstab(df["company_size"], df["status"])[["MQL", "SQL", "Client"]].reindex(size_order)
    melted = ct_s.reset_index().melt(id_vars="company_size", var_name="Statut", value_name="Leads")

    fig_stack = px.bar(
        melted, x="company_size", y="Leads", color="Statut",
        color_discrete_map=STATUS_PAL, barmode="stack",
        text="Leads",
        labels={"company_size": "Taille d'entreprise (salariés)", "Leads": "Nombre de leads"},
        category_orders={"company_size": size_order, "Statut": ["MQL", "SQL", "Client"]},
    )
    fig_stack.update_traces(
        textposition="inside", textfont_size=13,
        hovertemplate="Taille: %{x}<br>Statut: %{data.name}<br>Leads: %{y}<extra></extra>",
    )
    fig_stack.update_layout(
        height=420, margin=dict(t=20, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, title=""),
        yaxis=dict(dtick=1),
    )
    st.plotly_chart(fig_stack, use_container_width=True)

# ── Tableau récap ──────────────────────────────────────────────────────
st.divider()
st.subheader("Détail par canal")
display = camps[["channel", "cost", "impressions", "clicks", "conversions", "CTR", "taux_conv", "CPL"]].copy()
display.columns = ["Canal", "Budget (€)", "Impressions", "Clics", "Conversions", "CTR", "Tx Conv.", "CPL (€)"]
display["CTR"] = display["CTR"].apply(lambda x: f"{x:.2%}")
display["Tx Conv."] = display["Tx Conv."].apply(lambda x: f"{x:.2%}")
display["CPL (€)"] = display["CPL (€)"].apply(lambda x: f"{x:.2f}")
st.dataframe(display, use_container_width=True, hide_index=True)

st.divider()
st.caption("Dashboard réalisé avec Streamlit & Plotly · Données NovaRetail Octobre 2025")
