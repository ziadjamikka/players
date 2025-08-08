# app.py
# -*- coding: utf-8 -*-
import os
import pandas as pd
import numpy as np
import re
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output, State, dash_table
import dash_bootstrap_components as dbc

# ---------------------------
# Theme and colors
# ---------------------------
THEME = dbc.themes.LUX
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = px.colors.qualitative.Set2

# ---------------------------
# Load data
# ---------------------------
CSV_PATH = "players_3120.csv"
if not os.path.exists(CSV_PATH) and os.path.exists("/mnt/data/players_3120.csv"):
    CSV_PATH = "/mnt/data/players_3120.csv"

df = pd.read_csv(CSV_PATH)

# Convert numeric columns
numeric_cols = [
    "Age", "Best overall", "Growth", "Total attacking", "Total skill",
    "Total movement", "Total power", "Total mentality", "Total defending",
    "Total goalkeeping", "Total stats", "Base stats", "International reputation",
    "Overall rating", "Potential"
]
for col in numeric_cols:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Column mapping
NAME_COL = "name" if "name" in df.columns else "Name"
POSITION_COL = "Best position" if "Best position" in df.columns else "Position"
VALUE_COL = "Value" if "Value" in df.columns else None
OVERALL_COL = "Overall rating" if "Overall rating" in df.columns else "Best overall"
POTENTIAL_COL = "Potential" if "Potential" in df.columns else None
AGE_COL = "Age" if "Age" in df.columns else None

# Parse value column to numbers
def parse_value(v):
    if pd.isna(v):
        return np.nan
    if isinstance(v, (int, float)):
        return v
    s = str(v).upper().replace(",", "")
    s = re.sub(r"[^\d\.KMB]", "", s)
    mult = 1
    if s.endswith("K"):
        mult = 1_000; s = s[:-1]
    elif s.endswith("M"):
        mult = 1_000_000; s = s[:-1]
    elif s.endswith("B"):
        mult = 1_000_000_000; s = s[:-1]
    try:
        return float(s) * mult
    except:
        return np.nan

if VALUE_COL:
    df["Value_num"] = df[VALUE_COL].apply(parse_value)

RADAR_COLS = [c for c in [
    "Total attacking", "Total skill", "Total movement", "Total power",
    "Total mentality", "Total defending", "Total goalkeeping"
] if c in df.columns]

# ---------------------------
# Layout Components
# ---------------------------
def sidebar():
    return dbc.Card([
        html.H5("Filters"),
        dbc.Label("Search by name"),
        dcc.Input(id="name-search", type="text", placeholder="Player name...", className="form-control mb-3"),

        dbc.Label("Positions"),
        dcc.Dropdown(id="position-dd", options=[{"label": p, "value": p} for p in sorted(df[POSITION_COL].dropna().unique())],
                     multi=True, placeholder="Select position(s)", className="mb-3"),

        dbc.Label("Age range"),
        dcc.RangeSlider(id="age-range",
                        min=int(df[AGE_COL].min()), max=int(df[AGE_COL].max()),
                        value=[18, 30],
                        marks={int(df[AGE_COL].min()): str(int(df[AGE_COL].min())),
                               int(df[AGE_COL].max()): str(int(df[AGE_COL].max()))}),
        html.Div(id="age-range-text", className="small text-muted mb-3"),

        dbc.Label("Overall rating range"),
        dcc.RangeSlider(id="overall-range",
                        min=int(df[OVERALL_COL].min()), max=int(df[OVERALL_COL].max()),
                        value=[int(df[OVERALL_COL].min()), int(df[OVERALL_COL].max())],
                        marks={int(df[OVERALL_COL].min()): str(int(df[OVERALL_COL].min())),
                               int(df[OVERALL_COL].max()): str(int(df[OVERALL_COL].max()))}),
        html.Div(id="overall-range-text", className="small text-muted mb-3"),

        dbc.Button("Apply Filters", id="apply-filters", color="primary", className="w-100"),
        html.Hr(),
        dbc.Button("Download CSV", id="download-btn", color="secondary", className="w-100"),
        dcc.Download(id="download-csv")
    ], body=True)

def kpi_card(title, value):
    return dbc.Card(dbc.CardBody([html.H6(title, className="text-muted"), html.H4(value)]), className="shadow-sm")

def radar_chart(player_row):
    vals = [player_row[c].values[0] if c in player_row.columns and pd.notna(player_row[c].values[0]) else 0 for c in RADAR_COLS]
    angles = RADAR_COLS + [RADAR_COLS[0]]
    vals_close = vals + [vals[0]]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=vals_close, theta=angles, fill="toself", name=player_row[NAME_COL].values[0]))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True)), showlegend=False)
    return fig

# ---------------------------
# App
# ---------------------------
app = Dash(__name__, external_stylesheets=[THEME])
server = app.server

app.layout = dbc.Container([
    html.H2("🏟 Football Players Dashboard"),
    dbc.Row([
        dbc.Col(sidebar(), md=3),
        dbc.Col([
            dbc.Row([
                dbc.Col(kpi_card("Players", "—"), md=2, id="kpi-count"),
                dbc.Col(kpi_card("Avg Age", "—"), md=2, id="kpi-age"),
                dbc.Col(kpi_card("Avg Overall", "—"), md=2, id="kpi-overall"),
                dbc.Col(kpi_card("Avg Potential", "—"), md=3, id="kpi-potential"),
                dbc.Col(kpi_card("Avg Total Stats", "—"), md=3, id="kpi-total-stats"),
            ]),
            html.Hr(),
            dbc.Row([dbc.Col(dcc.Graph(id="hist-overall"), md=6),
                     dbc.Col(dcc.Graph(id="bar-top-total-stats"), md=6)]),
            html.Hr(),
            dbc.Row([dbc.Col(dcc.Graph(id="radar-graph"), md=12)]),
            html.Hr(),
            dbc.Row([dbc.Col(dash_table.DataTable(id="players-table",
                                                  columns=[{"name": c, "id": c} for c in df.columns],
                                                  page_size=10,
                                                  filter_action="native",
                                                  sort_action="native",
                                                  style_table={"overflowX": "auto"}), md=12)])
        ], md=9)
    ])
], fluid=True)

# ---------------------------
# Helpers
# ---------------------------
def filter_data(name, pos, age_range, overall_range):
    temp = df.copy()
    if name:
        temp = temp[temp[NAME_COL].str.contains(name, case=False, na=False)]
    if pos:
        temp = temp[temp[POSITION_COL].isin(pos)]
    if age_range:
        temp = temp[(temp[AGE_COL] >= age_range[0]) & (temp[AGE_COL] <= age_range[1])]
    if overall_range:
        temp = temp[(temp[OVERALL_COL] >= overall_range[0]) & (temp[OVERALL_COL] <= overall_range[1])]
    return temp

# ---------------------------
# Callbacks
# ---------------------------
@app.callback(
    Output("age-range-text", "children"),
    Output("overall-range-text", "children"),
    Input("age-range", "value"),
    Input("overall-range", "value")
)
def update_range_text(age_range, overall_range):
    return f"{age_range[0]} - {age_range[1]} years", f"{overall_range[0]} - {overall_range[1]} rating"

@app.callback(
    Output("kpi-count", "children"),
    Output("kpi-age", "children"),
    Output("kpi-overall", "children"),
    Output("kpi-potential", "children"),
    Output("kpi-total-stats", "children"),
    Output("hist-overall", "figure"),
    Output("bar-top-total-stats", "figure"),
    Output("radar-graph", "figure"),
    Output("players-table", "data"),
    Input("apply-filters", "n_clicks"),
    State("name-search", "value"),
    State("position-dd", "value"),
    State("age-range", "value"),
    State("overall-range", "value"),
    prevent_initial_call=False
)
def update_dashboard(n, name, pos, age_range, overall_range):
    filtered = filter_data(name, pos, age_range, overall_range)
    k1 = kpi_card("Players", len(filtered))
    k2 = kpi_card("Avg Age", round(filtered[AGE_COL].mean(), 1))
    k3 = kpi_card("Avg Overall", round(filtered[OVERALL_COL].mean(), 1))
    k4 = kpi_card("Avg Potential", round(filtered[POTENTIAL_COL].mean(), 1) if POTENTIAL_COL else "—")
    k5 = kpi_card("Avg Total Stats", round(filtered["Total stats"].mean(), 1) if "Total stats" in filtered.columns else "—")

    hist_fig = px.histogram(filtered, x=OVERALL_COL, nbins=20, title="Overall Rating Distribution")
    top_stats = filtered.sort_values("Total stats", ascending=False).head(10) if "Total stats" in filtered.columns else pd.DataFrame()
    bar_fig = px.bar(top_stats, x=NAME_COL, y="Total stats", title="Top 10 Players by Total Stats") if not top_stats.empty else go.Figure()

    radar_fig = go.Figure()
    if not filtered.empty and RADAR_COLS:
        radar_fig = radar_chart(filtered.head(1))

    return k1, k2, k3, k4, k5, hist_fig, bar_fig, radar_fig, filtered.to_dict("records")

@app.callback(
    Output("download-csv", "data"),
    Input("download-btn", "n_clicks"),
    State("name-search", "value"),
    State("position-dd", "value"),
    State("age-range", "value"),
    State("overall-range", "value"),
    prevent_initial_call=True
)
def download_data(n, name, pos, age_range, overall_range):
    filtered = filter_data(name, pos, age_range, overall_range)
    return dcc.send_data_frame(filtered.to_csv, "filtered_players.csv", index=False)

# ---------------------------
# Run
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True, port=8050)
