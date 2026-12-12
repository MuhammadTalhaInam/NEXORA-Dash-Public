
from pathlib import Path
import sqlite3
import pandas as pd
import plotly.express as px

from dash import Dash, html, dcc, Input, Output, State, ctx, dash_table, no_update
from dash import _dash_renderer

# React compatibility for Dash Mantine Components 3.0.0
_dash_renderer._set_react_version("19.2.4")
import dash_mantine_components as dmc
from modules import intern_explorer as intern_backend

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "database" / "nexora.db"

# PHASE 5.9 — isolated task-management backend candidate
import sys as _task_sys
_task_candidate_dir = str(ROOT / "phase59_candidates")
if _task_candidate_dir not in _task_sys.path:
    _task_sys.path.insert(0, _task_candidate_dir)

from modules import task_management as task_backend

# PHASE 5.10 — isolated data import candidate
import sys as _phase510_sys
_phase510_dir = str(ROOT / "phase510_candidates")
if _phase510_dir not in _phase510_sys.path:
    _phase510_sys.path.insert(0, _phase510_dir)
import data_import as import_backend


COLORS = {
    "background": "#F5F7FC",
    "panel": "#FFFFFF",
    "border": "#E2E8F0",
    "text": "#172554",
    "muted": "#64748B",
    "blue": "#315EFB",
    "cyan": "#06B6D4",
    "purple": "#7657E8",
    "green": "#0FAE83",
    "orange": "#F59E0B",
}

from datetime import datetime
import io
def load_demo_data():
    with sqlite3.connect(DB_PATH) as conn:
        interns = pd.read_sql_query("SELECT * FROM demo_interns", conn)
        tasks = pd.read_sql_query("SELECT * FROM demo_tasks", conn)
    return interns, tasks



def load_workspace_data(source):
    if source == "DEMO":
        return load_demo_data()

    with sqlite3.connect(DB_PATH) as conn:
        interns = pd.read_sql_query("SELECT * FROM interns", conn)
        tasks = pd.read_sql_query("SELECT * FROM tasks", conn)

    return interns, tasks

def make_chart_layout(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=COLORS["muted"], family="Inter, Arial"),
        margin=dict(l=15, r=15, t=35, b=15),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor=COLORS["border"]
    )
    fig.update_yaxes(
        gridcolor="#E2E8F0",
        zeroline=False,
        linecolor=COLORS["border"]
    )
    return fig

def metric_card(label, value, subtitle, accent):
    accent_colors = {
        "blue": "#2563EB",
        "green": "#10B981",
        "purple": "#4F46E5",
        "cyan": "#06B6D4",
        "orange": "#F59E0B",
    }

    icons = {
        "TOTAL INTERNS": "👥",
        "COMPLETED INTERNS": "✓",
        "AVERAGE PROGRESS": "↗",
        "TOTAL TASKS": "▤",
        "ON-TIME SUBMISSIONS": "◷",
    }

    accent_color = accent_colors.get(accent, "#2563EB")
    icon = icons.get(label, "•")

    return dmc.Card(
        children=[
            html.Div(
                [
                    dmc.Text(label, className="metric-label"),
                    html.Div(
                        icon,
                        className="metric-icon-badge",
                        style={
                            "color": accent_color,
                            "backgroundColor": f"{accent_color}18",
                            "border": f"1px solid {accent_color}35",
                        }
                    ),
                ],
                className="metric-card-heading"
            ),
            dmc.Title(
                value,
                order=2,
                className="metric-value"
            ),
            dmc.Text(
                subtitle,
                className="metric-subtitle"
            ),
        ],
        className="metric-card",
        withBorder=True,
        radius="lg",
        shadow="sm",
        style={
            "borderTop": f"3px solid {accent_color}",
            "borderLeft": "1px solid #CBD5E1",
        },
    )

interns_demo, tasks_demo = load_demo_data()

tracks = sorted(interns_demo["track"].dropna().astype(str).unique())
statuses = sorted(
    interns_demo["internship_status"].dropna().astype(str).unique()
)

app = Dash(
    __name__,
    title="NEXORA | Internship Intelligence",
    suppress_callback_exceptions=True
)

sidebar = html.Div(
    [
        html.Div(
            [
                html.Div("N", className="brand-symbol"),
                html.Div([
                    html.Div("NEXORA", className="brand-name"),
                    html.Div("INTERNSHIP INTELLIGENCE", className="brand-caption")
                ])
            ],
            className="brand-area"
        ),
        html.Div("WORKSPACE", className="nav-section-label"),
        html.Div(
            "▦   Executive Overview",
            id="sidebar-nav-overview",
            className="nav-item",
            n_clicks=0,
            role="button",
            tabIndex=0
        ),
        html.Div(
            "♙   Intern Explorer",
            id="sidebar-nav-interns",
            className="nav-item",
            n_clicks=0,
            role="button",
            tabIndex=0
        ),
        html.Div(
            "◫   Task Management",
            id="sidebar-nav-tasks",
            className="nav-item",
            n_clicks=0,
            role="button",
            tabIndex=0
        ),
        html.Div(
            "◈   Certificate Management",
            id="sidebar-nav-certificates",
            className="nav-item",
            n_clicks=0,
            role="button",
            tabIndex=0
        ),
        html.Div(
            "▤   Reports & Exports",
            id="sidebar-nav-reports",
            className="nav-item",
            n_clicks=0,
            role="button",
            tabIndex=0
        ),
        html.Div(
            "⇧   Data Import",
            id="sidebar-nav-import",
            className="nav-item",
            n_clicks=0,
            role="button",
            tabIndex=0
        ),
        html.Div(className="sidebar-spacer"),
        html.Div(
            [
                html.Div("COORDINATOR WORKSPACE", className="profile-caption"),
                html.Div("Single-user access", className="profile-name"),
                html.Div("Local database connected", className="connection-status")
            ],
            className="profile-card"
        )
    ],
    className="sidebar"
)

header = html.Div(
    [
        html.Div([
            html.Div("INTERNSHIP MANAGEMENT / OVERVIEW", className="eyebrow"),
            html.H1("Executive Overview", className="page-title"),
            html.P(
                "Monitor internship performance, progress and activity.",
                className="page-description"
            )
        ]),
        html.Div([
            html.Div(
                "●  COORDINATOR WORKSPACE",
                id="source-badge",
                className="demo-badge"
            ),
            html.Div(
                "Operational records · Coordinator-managed",
                id="source-note",
                className="demo-note"
            )
        ], className="header-right")
    ],
    className="page-header"
)

filters = dmc.Card(
    [
        html.Div([
            html.Div([
                html.Label("INTERNSHIP TRACK", className="filter-label"),
                dcc.Dropdown(
                    id="track-filter",
                    options=[{"label": "All tracks", "value": "ALL"}] +
                            [{"label": t, "value": t} for t in tracks],
                    value="ALL",
                    clearable=False,
                    className="nexora-dropdown"
                )
            ], className="filter-control"),
            html.Div([
                html.Label("INTERNSHIP STATUS", className="filter-label"),
                dcc.Dropdown(
                    id="status-filter",
                    options=[{"label": "All statuses", "value": "ALL"}] +
                            [{"label": s, "value": s} for s in statuses],
                    value="ALL",
                    clearable=False,
                    className="nexora-dropdown"
                )
            ], className="filter-control"),
            html.Div([
                html.Label("DATA SOURCE", className="filter-label"),
                dcc.Dropdown(
                    id="source-filter",
                    options=[
                        {"label": "Coordinator Workspace", "value": "WORKSPACE"},
                        {"label": "Demo Preview", "value": "DEMO"}
                    ],
                    value="WORKSPACE",
                    clearable=False,
                    className="nexora-dropdown"
                )
            ], className="filter-control source-control")
        ], className="filter-grid")
    ],
    className="filter-panel",
    withBorder=True,
    radius="lg"
)

app.layout = dmc.MantineProvider(
    html.Div(
        [
            sidebar,
            html.Main(
                [
                    header,
                    filters,
                    html.Div(id="record-summary", className="record-summary"),
                    html.Div(
                        id="kpi-container",
                        className="kpi-grid"
                    ),
                    html.Div(
                        [
                            dmc.Card(
                                [
                                    html.Div([
                                        html.Div("Internship Status", className="chart-title"),
                                        html.Div("Distribution across demo records", className="chart-subtitle")
                                    ]),
                                    dcc.Graph(
                                        id="status-chart",
                                        config={"displayModeBar": False},
                                        className="dashboard-chart"
                                    )
                                ],
                                className="chart-panel",
                                withBorder=True,
                                radius="lg"
                            ),
                            dmc.Card(
                                [
                                    html.Div([
                                        html.Div("Interns by Track", className="chart-title"),
                                        html.Div("Number of demo interns in each track", className="chart-subtitle")
                                    ]),
                                    dcc.Graph(
                                        id="track-chart",
                                        config={"displayModeBar": False},
                                        className="dashboard-chart"
                                    )
                                ],
                                className="chart-panel",
                                withBorder=True,
                                radius="lg"
                            )
                        ],
                        className="chart-grid"
                    ),
                    dmc.Card(
                        [
                            html.Div([
                                html.Div("Weekly Task Activity", className="chart-title"),
                                html.Div("Task assignments recorded by week", className="chart-subtitle")
                            ]),
                            dcc.Graph(
                                id="activity-chart",
                                config={"displayModeBar": False},
                                className="activity-chart"
                            )
                        ],
                        className="chart-panel activity-panel",
                        withBorder=True,
                        radius="lg"
                    ),

                    # NEXORA_PHASE3_LAYOUT
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Div("Internship Intelligence", className="phase3-eyebrow"),
                                    html.H2("Performance & Insights", className="phase3-heading"),
                                    html.P(
                                        "A deeper view of intern activity, track performance and operational health.",
                                        className="phase3-description"
                                    )
                                ],
                                className="phase3-header"
                            ),

                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.Div("Recent Intern Records", className="phase3-card-title"),
                                            html.Div(
                                                "Latest joining cohorts and their progress",
                                                className="phase3-card-subtitle"
                                            ),
                                            html.Div(id="recent-activity-container")
                                        ],
                                        className="phase3-panel"
                                    ),

                                    html.Div(
                                        [
                                            html.Div("Track Leaderboard", className="phase3-card-title"),
                                            html.Div(
                                                "Track-wise completion and progress performance",
                                                className="phase3-card-subtitle"
                                            ),
                                            html.Div(id="track-leaderboard-container")
                                        ],
                                        className="phase3-panel"
                                    )
                                ],
                                className="phase3-two-column"
                            ),

                            html.Div(
                                [
                                    html.Div("Performance Distribution", className="phase3-card-title"),
                                    html.Div(
                                        "Interns grouped by their recorded performance category",
                                        className="phase3-card-subtitle"
                                    ),
                                    html.Div(id="performance-indicators-container")
                                ],
                                className="phase3-panel phase3-section-gap"
                            ),

                            html.Div(
                                [
                                    html.Div("Quick Insights", className="phase3-card-title"),
                                    html.Div(
                                        "Automatically generated from the selected dataset and filters",
                                        className="phase3-card-subtitle"
                                    ),
                                    html.Div(id="quick-insights-container")
                                ],
                                className="phase3-panel phase3-section-gap"
                            )
                        ],
                        className="phase3-wrapper"
                    ),


                    # NEXORA_PHASE52C_TASK_INTELLIGENCE
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Div(
                                        "TASK DELIVERY INTELLIGENCE",
                                        className="phase52c-eyebrow"
                                    ),
                                    html.H2(
                                        "Task Performance Analytics",
                                        className="phase52c-heading"
                                    ),
                                    html.P(
                                        "Monitor completion, submission quality "
                                        "and delivery performance across tracks.",
                                        className="phase52c-description"
                                    )
                                ],
                                className="phase52c-header"
                            ),

                            html.Div(
                                id="task-intelligence-kpis",
                                className="phase52c-kpi-grid"
                            ),

                            html.Div(
                                [
                                    dmc.Card(
                                        [
                                            html.Div("Task Status Distribution",
                                                     className="phase52c-card-title"),
                                            html.Div("Recorded task workflow status",
                                                     className="phase52c-card-subtitle"),
                                            dcc.Graph(
                                                id="task-status-chart",
                                                config={"displayModeBar": False}
                                            )
                                        ],
                                        className="phase52c-panel",
                                        withBorder=True,
                                        radius="lg"
                                    ),

                                    dmc.Card(
                                        [
                                            html.Div("Submission Quality",
                                                     className="phase52c-card-title"),
                                            html.Div("On-time, late and pending submissions",
                                                     className="phase52c-card-subtitle"),
                                            dcc.Graph(
                                                id="submission-quality-chart",
                                                config={"displayModeBar": False}
                                            )
                                        ],
                                        className="phase52c-panel",
                                        withBorder=True,
                                        radius="lg"
                                    )
                                ],
                                className="phase52c-chart-grid"
                            ),

                            dmc.Card(
                                [
                                    html.Div("Track-wise Task Delivery",
                                             className="phase52c-card-title"),
                                    html.Div(
                                        "Task status comparison across internship tracks",
                                        className="phase52c-card-subtitle"
                                    ),
                                    dcc.Graph(
                                        id="track-delivery-chart",
                                        config={"displayModeBar": False}
                                    )
                                ],
                                className="phase52c-panel phase52c-track-panel",
                                withBorder=True,
                                radius="lg"
                            ),

                            html.Div(
                                id="task-intelligence-note",
                                className="phase52c-note"
                            )
                        ],
                        className="phase52c-wrapper"
                    ),


                    # NEXORA_PHASE52D_RISK_LAYOUT
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Div(
                                        "PROACTIVE INTERN MONITORING",
                                        className="phase52d-eyebrow"
                                    ),
                                    html.H2(
                                        "Active Intern Risk Intelligence",
                                        className="phase52d-heading"
                                    ),
                                    html.P(
                                        "Identify delivery risks early using "
                                        "progress gaps, overdue tasks and "
                                        "submission quality.",
                                        className="phase52d-description"
                                    )
                                ],
                                className="phase52d-header"
                            ),

                            html.Div(
                                id="risk-overview-kpis",
                                className="phase52d-kpi-grid"
                            ),

                            dmc.Card(
                                [
                                    html.Div(
                                        "Active Intern Risk Distribution",
                                        className="phase52d-card-title"
                                    ),
                                    html.Div(
                                        "Risk classification of currently active interns",
                                        className="phase52d-card-subtitle"
                                    ),
                                    dcc.Graph(
                                        id="risk-distribution-chart",
                                        config={"displayModeBar": False}
                                    )
                                ],
                                className="phase52d-panel",
                                withBorder=True,
                                radius="lg"
                            ),

                            dmc.Card(
                                [
                                    html.Div(
                                        "At-Risk Interns",
                                        className="phase52d-card-title"
                                    ),
                                    html.Div(
                                        "High and medium risk interns with "
                                        "the indicators responsible for their classification.",
                                        className="phase52d-card-subtitle"
                                    ),
                                    html.Div(
                                        id="risk-table-summary",
                                        className="phase52d-table-summary"
                                    ),
                                    dash_table.DataTable(
                                        id="at-risk-interns-table",
                                        columns=[
                                            {"name": "Intern ID", "id": "intern_id"},
                                            {"name": "Intern Name", "id": "intern_name"},
                                            {"name": "Track", "id": "track"},
                                            {"name": "Risk", "id": "risk_level"},
                                            {"name": "Risk Indicators", "id": "risk_reasons"},
                                            {"name": "Progress", "id": "progress_percentage"},
                                            {"name": "Expected", "id": "expected_progress"},
                                            {"name": "Progress Gap", "id": "progress_gap"},
                                            {"name": "Overdue Tasks", "id": "overdue_tasks"},
                                            {"name": "Late Rate", "id": "late_rate"}
                                        ],
                                        data=[],
                                        page_action="native",
                                        page_size=10,
                                        sort_action="native",
                                        filter_action="native",
                                        style_table={
                                            "overflowX": "auto",
                                            "minWidth": "100%"
                                        },
                                        style_cell={
                                            "fontFamily": "Inter, Arial",
                                            "fontSize": "12px",
                                            "padding": "12px 10px",
                                            "textAlign": "left",
                                            "whiteSpace": "normal",
                                            "height": "auto",
                                            "minWidth": "90px",
                                            "maxWidth": "260px",
                                            "color": "#334155",
                                            "border": "1px solid #E2E8F0"
                                        },
                                        style_header={
                                            "backgroundColor": "#F1F5F9",
                                            "color": "#334155",
                                            "fontWeight": "700",
                                            "border": "1px solid #CBD5E1"
                                        },
                                        style_data_conditional=[
                                            {
                                                "if": {
                                                    "filter_query": '{risk_level} = "High"',
                                                    "column_id": "risk_level"
                                                },
                                                "backgroundColor": "#FEE2E2",
                                                "color": "#B91C1C",
                                                "fontWeight": "700"
                                            },
                                            {
                                                "if": {
                                                    "filter_query": '{risk_level} = "Medium"',
                                                    "column_id": "risk_level"
                                                },
                                                "backgroundColor": "#FEF3C7",
                                                "color": "#92400E",
                                                "fontWeight": "700"
                                            },
                                            {
                                                "if": {"row_index": "odd"},
                                                "backgroundColor": "#F8FAFC"
                                            }
                                        ]
                                    )
                                ],
                                className="phase52d-panel phase52d-table-panel",
                                withBorder=True,
                                radius="lg"
                            ),

                            html.Div(
                                id="risk-intelligence-note",
                                className="phase52d-note"
                            )
                        ],
                        className="phase52d-wrapper"
                    ),


                    # NEXORA_PHASE53_DECISION_LAYOUT
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Div(
                                        "COORDINATOR DECISION SUPPORT",
                                        className="phase53-eyebrow"
                                    ),
                                    html.H2(
                                        "Coordinator Decision Intelligence",
                                        className="phase53-heading"
                                    ),
                                    html.P(
                                        "Convert internship performance data "
                                        "into clear, evidence-based actions.",
                                        className="phase53-description"
                                    )
                                ],
                                className="phase53-header"
                            ),

                            html.Div(
                                id="decision-kpis",
                                className="phase53-kpi-grid"
                            ),

                            dmc.Card(
                                [
                                    html.Div(
                                        "Priority Action Center",
                                        className="phase53-card-title"
                                    ),
                                    html.Div(
                                        "Recommended follow-ups based on "
                                        "actual intern delivery indicators.",
                                        className="phase53-card-subtitle"
                                    ),
                                    html.Div(
                                        id="priority-actions",
                                        className="phase53-action-grid"
                                    )
                                ],
                                className="phase53-panel",
                                withBorder=True,
                                radius="lg"
                            ),

                            dmc.Card(
                                [
                                    html.Div(
                                        "Track-Level Decision Insights",
                                        className="phase53-card-title"
                                    ),
                                    html.Div(
                                        "Identify internship tracks that may "
                                        "need coordinator attention.",
                                        className="phase53-card-subtitle"
                                    ),
                                    html.Div(
                                        id="track-decisions",
                                        className="phase53-track-grid"
                                    )
                                ],
                                className="phase53-panel",
                                withBorder=True,
                                radius="lg"
                            ),

                            dmc.Card(
                                [
                                    html.Div(
                                        "Recommended Next Steps",
                                        className="phase53-card-title"
                                    ),
                                    html.Div(
                                        "Practical actions for the coordinator "
                                        "based on the selected data.",
                                        className="phase53-card-subtitle"
                                    ),
                                    html.Div(
                                        id="coordinator-next-steps",
                                        className="phase53-next-steps"
                                    )
                                ],
                                className="phase53-panel",
                                withBorder=True,
                                radius="lg"
                            ),

                            html.Div(
                                id="decision-intelligence-note",
                                className="phase53-note"
                            )
                        ],
                        className="phase53-wrapper"
                    ),

                    html.Div(
                        "NEXORA • Internship Intelligence Platform",
                        className="footer-note"
                    )
                ],
                className="main-content"
            )
        ],
        className="app-shell"
    )
)



# ============================================================
# NEXORA INTERN EXPLORER UI
# ============================================================

original_overview_layout = app.layout

intern_filter_options = intern_backend.get_filter_options()

intern_explorer_layout = html.Div(
    [
        html.Div([
            html.Div("INTERN MANAGEMENT / RECORDS", style={
                "fontSize": "11px", "letterSpacing": "2px",
                "color": "#64748B", "fontWeight": "700"
            }),
            html.H1("Intern Explorer", style={
                "fontSize": "30px", "margin": "8px 0",
                "color": "#172554"
            }),
            html.P(
                "Manage intern profiles, records and progress.",
                style={"color": "#64748B", "margin": "0"}
            )
        ], style={"marginBottom": "24px"}),

        html.Div([
            html.Div("COORDINATOR WORKSPACE", style={
                "color": "#315EFB", "fontWeight": "700",
                "fontSize": "12px", "letterSpacing": "1px"
            }),
            html.Div(
                "Only coordinator-entered records appear here. "
                "Demo Preview records are separate and read-only.",
                style={"color": "#64748B", "fontSize": "13px",
                       "marginTop": "7px"}
            )
        ], style={
            "background": "#EFF4FF", "border": "1px solid #DCE5F2",
            "padding": "16px 18px", "borderRadius": "12px",
            "marginBottom": "22px"
        }),

        html.Div([
            html.Div([
                html.Label("Search interns", className="intern-label"),
                dcc.Input(
                    id="intern-search",
                    placeholder="Search by ID, name or track...",
                    debounce=True,
                    style={"width": "100%"}
                )
            ], style={"flex": "2", "minWidth": "220px"}),

            html.Div([
                html.Label("Track", className="intern-label"),
                dcc.Dropdown(
                    id="intern-track-filter",
                    options=[{"label": "All tracks", "value": "ALL"}] + [
                        {"label": x, "value": x}
                        for x in intern_filter_options["tracks"]
                    ],
                    value="ALL",
                    clearable=False
                )
            ], style={"flex": "1", "minWidth": "190px"}),

            html.Div([
                html.Label("Internship status", className="intern-label"),
                dcc.Dropdown(
                    id="intern-status-filter",
                    options=[{"label": "All statuses", "value": "ALL"}] + [
                        {"label": x, "value": x}
                        for x in intern_backend.STATUSES
                    ],
                    value="ALL",
                    clearable=False
                )
            ], style={"flex": "1", "minWidth": "180px"})
        ], style={
            "display": "flex", "gap": "16px",
            "flexWrap": "wrap", "marginBottom": "20px"
        }),

        html.H3("Intern Records", style={
            "color": "#172554", "marginBottom": "12px"
        }),

        dash_table.DataTable(
            id="intern-table",
            columns=[
                {"name": "Intern ID", "id": "intern_id"},
                {"name": "Name", "id": "intern_name"},
                {"name": "Track", "id": "track"},
                {"name": "Status", "id": "internship_status"},
                {"name": "Progress (%)", "id": "progress_percentage"},
                {"name": "Assigned", "id": "assigned_tasks"},
                {"name": "Completed", "id": "completed_tasks"}
            ],
            data=[],
            row_selectable="single",
            selected_rows=[],
            page_size=10,
            sort_action="native",
            style_table={"overflowX": "auto"},
            style_header={
                "backgroundColor": "#EEF2FF",
                "color": "#334155",
                "fontWeight": "700",
                "border": "1px solid #E2E8F0",
                "padding": "13px",
                "textAlign": "left"
            },
            style_cell={
                "backgroundColor": "#FFFFFF",
                "color": "#334155",
                "border": "1px solid #E2E8F0",
                "padding": "12px",
                "fontSize": "13px",
                "textAlign": "left",
                "minWidth": "90px",
                "whiteSpace": "normal",
                "height": "auto"
            },
            style_data_conditional=[
                {
                    "if": {"state": "selected"},
                    "backgroundColor": "#DBEAFE",
                    "border": "1px solid #315EFB"
                },
                {
                    "if": {"row_index": "odd"},
                    "backgroundColor": "#F8FAFC"
                }
            ]
        ),

        html.Div([
            html.H3("Intern Profile", style={
                "color": "#172554", "marginTop": "30px"
            }),
            html.P(
                "Enter a new profile or select an existing intern to edit.",
                style={"color": "#64748B", "fontSize": "13px"}
            ),

            html.Div([
                html.Div([
                    html.Label("Intern ID *", className="intern-label"),
                    dcc.Input(id="ie-id", placeholder="e.g. INT-001")
                ]),
                html.Div([
                    html.Label("Full name *", className="intern-label"),
                    dcc.Input(id="ie-name", placeholder="Intern full name")
                ]),
                html.Div([
                    html.Label("Track *", className="intern-label"),
                    dcc.Input(id="ie-track", placeholder="Enter internship track")
                ]),
                html.Div([
                    html.Label("Joining date", className="intern-label"),
                    dcc.Input(id="ie-joining", type="date")
                ]),
                html.Div([
                    html.Label("Duration", className="intern-label"),
                    dcc.Input(id="ie-duration", placeholder="e.g. 6 Weeks")
                ]),
                html.Div([
                    html.Label("Duration (weeks)", className="intern-label"),
                    dcc.Input(id="ie-weeks", type="number", min=0, step=1, value=0)
                ]),
                html.Div([
                    html.Label("Internship end date", className="intern-label"),
                    dcc.Input(id="ie-end-date", type="date")
                ]),
                html.Div([
                    html.Label("Internship mode", className="intern-label"),
                    dcc.Dropdown(
                        id="ie-mode",
                        options=[{"label": x, "value": x}
                                 for x in intern_backend.MODES],
                        value="Not Set",
                        clearable=False
                    )
                ]),
                html.Div([
                    html.Label("Assigned tasks", className="intern-label"),
                    dcc.Input(id="ie-assigned", type="number", min=0, step=1, value=0)
                ]),
                html.Div([
                    html.Label("Completed tasks", className="intern-label"),
                    dcc.Input(id="ie-completed", type="number", min=0, step=1, value=0)
                ]),
                html.Div([
                    html.Label("Progress (%)", className="intern-label"),
                    dcc.Input(id="ie-progress", type="number", min=0, max=100, step=0.1, value=0)
                ]),
                html.Div([
                    html.Label("On-time rate (%)", className="intern-label"),
                    dcc.Input(id="ie-ontime", type="number", min=0, max=100, step=0.1, value=0)
                ]),
                html.Div([
                    html.Label("Performance score", className="intern-label"),
                    dcc.Input(id="ie-score", type="number", min=0, max=100)
                ]),
                html.Div([
                    html.Label("Internship status", className="intern-label"),
                    dcc.Dropdown(
                        id="ie-status",
                        options=[{"label": x, "value": x}
                                 for x in intern_backend.STATUSES],
                        value="Not Set",
                        clearable=False
                    )
                ]),
                html.Div([
                    html.Label("Performance category", className="intern-label"),
                    dcc.Dropdown(
                        id="ie-category",
                        options=[{"label": x, "value": x}
                                 for x in intern_backend.PERFORMANCE_CATEGORIES],
                        value="Not Set",
                        clearable=False
                    )
                ]),
                html.Div([
                    html.Label("Record status", className="intern-label"),
                    dcc.Dropdown(
                        id="ie-active",
                        options=[
                            {"label": "Active", "value": 1},
                            {"label": "Inactive", "value": 0}
                        ],
                        value=1,
                        clearable=False
                    )
                ])
            ], className="intern-form-grid"),

            html.Div([
                html.Button(
                    "Save Intern", id="intern-save",
                    n_clicks=0, className="intern-primary-button"
                ),
                html.Button(
                    "Delete Selected", id="intern-delete",
                    n_clicks=0, className="intern-danger-button"
                ),
                html.Div(id="intern-message", style={
                    "color": "#0F766E", "fontSize": "13px",
                    "alignSelf": "center"
                })
            ], style={
                "display": "flex", "gap": "12px",
                "flexWrap": "wrap", "marginTop": "20px"
            }),

            dcc.ConfirmDialog(
                id="intern-delete-confirm",
                message=(
                    "Delete this intern and all tasks assigned to this intern? "
                    "This action cannot be undone."
                )
            )
        ], style={
            "background": "#FFFFFF", "border": "1px solid #E2E8F0",
            "borderRadius": "14px", "padding": "22px",
            "marginTop": "22px"
        }),

        # NEXORA_PHASE54_PERFORMANCE_LAYOUT
        html.Div([
            html.Div([
                html.Div([
                    html.H3(
                        "Individual Performance Intelligence",
                        style={"margin": "0", "color": "#0F172A"}
                    ),
                    html.P(
                        "Review an intern's progress, task history and performance.",
                        style={"color": "#64748B", "marginTop": "6px"}
                    )
                ]),
                html.Div([
                    html.Label(
                        "Select Intern",
                        style={"fontWeight": "600", "display": "block",
                               "marginBottom": "7px"}
                    ),
                    dcc.Dropdown(
                        id="performance-intern-selector",
                        options=[],
                        value=None,
                        placeholder="Select an intern...",
                        clearable=False
                    )
                ], style={"minWidth": "260px", "flex": "1"})
            ], style={
                "display": "flex", "gap": "20px",
                "justifyContent": "space-between",
                "alignItems": "center", "flexWrap": "wrap"
            }),

            html.Div(
                id="intern-performance-note",
                style={"marginTop": "16px"}
            ),

            html.Div(
                id="intern-performance-kpis",
                style={
                    "display": "grid",
                    "gridTemplateColumns":
                        "repeat(auto-fit, minmax(180px, 1fr))",
                    "gap": "14px",
                    "marginTop": "18px"
                }
            ),

            html.Div([
                html.Div([
                    html.H4("Weekly Task Progress"),
                    dcc.Graph(
                        id="intern-weekly-chart",
                        config={"displayModeBar": False}
                    )
                ], style={
                    "background": "#FFFFFF",
                    "border": "1px solid #CBD5E1",
                    "borderRadius": "12px",
                    "padding": "14px",
                    "flex": "1",
                    "minWidth": "280px"
                }),

                html.Div([
                    html.H4("Task Status Distribution"),
                    dcc.Graph(
                        id="intern-task-status-chart",
                        config={"displayModeBar": False}
                    )
                ], style={
                    "background": "#FFFFFF",
                    "border": "1px solid #CBD5E1",
                    "borderRadius": "12px",
                    "padding": "14px",
                    "flex": "1",
                    "minWidth": "280px"
                })
            ], style={
                "display": "flex", "gap": "18px",
                "flexWrap": "wrap", "marginTop": "18px"
            }),

            html.Div(
                id="intern-performance-insights",
                style={"marginTop": "18px"}
            )

        ], style={
            "background": "#FFFFFF",
            "border": "1px solid #CBD5E1",
            "borderRadius": "14px",
            "padding": "22px",
            "marginTop": "22px",
            "boxShadow": "0 4px 12px rgba(15,23,42,0.04)"
        })

    ],
    style={"padding": "30px", "background": "#F5F7FC", "minHeight": "100vh"}
)


# ============================================================
# NEXORA_PHASE55_REPORTS_LAYOUT
# PHASE 5.5 — ADVANCED REPORTING & EXPORT INTELLIGENCE
# ============================================================

reports_tab_content = html.Div(
    [
        html.Div([
            html.Div(
                "REPORTING / EXPORT INTELLIGENCE",
                style={
                    "fontSize": "11px", "letterSpacing": "2px",
                    "color": "#64748B", "fontWeight": "700"
                }
            ),
            html.H1(
                "Reports & Exports",
                style={
                    "fontSize": "30px", "margin": "8px 0",
                    "color": "#172554"
                }
            ),
            html.P(
                "Generate structured individual and cohort performance reports.",
                style={"color": "#64748B", "margin": "0"}
            )
        ], style={"marginBottom": "24px"}),

        html.Div([
            html.Div([
                html.Label("Data source", className="intern-label"),
                dcc.Dropdown(
                    id="report-source-selector",
                    options=[
                        {"label": "Demo Preview", "value": "DEMO"},
                        {"label": "Coordinator Workspace", "value": "WORKSPACE"}
                    ],
                    value="DEMO",
                    clearable=False
                )
            ], style={"flex": "1", "minWidth": "220px"}),

            html.Div([
                html.Label("Report type", className="intern-label"),
                dcc.Dropdown(
                    id="report-type-selector",
                    options=[
                        {"label": "Cohort Performance Report", "value": "COHORT"},
                        {"label": "Individual Intern Report", "value": "INDIVIDUAL"}
                    ],
                    value="COHORT",
                    clearable=False
                )
            ], style={"flex": "1", "minWidth": "220px"}),

            html.Div([
                html.Label("Select intern (individual report)", className="intern-label"),
                dcc.Dropdown(
                    id="report-intern-selector",
                    options=[],
                    value=None,
                    placeholder="Select an intern...",
                    clearable=True,
                    disabled=True,
                    style={"opacity": "0.55"}
                )
            ], style={"flex": "1.5", "minWidth": "260px"})
        ], style={
            "display": "flex", "gap": "16px",
            "flexWrap": "wrap", "marginBottom": "22px"
        }),

        html.Div([
            html.Div([
                html.Div(
                    "PDF REPORT",
                    style={
                        "fontSize": "11px", "fontWeight": "700",
                        "letterSpacing": "1.5px", "color": "#64748B"
                    }
                ),
                html.H3(
                    "Shareable PDF document",
                    style={"color": "#172554", "margin": "10px 0 6px"}
                ),
                html.P(
                    "Professional report with NEXORA heading, metrics and tables.",
                    style={"color": "#64748B", "fontSize": "13px"}
                ),
                html.Button(
                    "Download PDF Report",
                    id="report-pdf-button",
                    n_clicks=0,
                    style={
                        "background": "#315EFB", "color": "#FFFFFF",
                        "border": "none", "borderRadius": "8px",
                        "padding": "12px 18px", "fontWeight": "700",
                        "cursor": "pointer", "marginTop": "8px"
                    }
                )
            ], style={
                "flex": "1", "minWidth": "260px",
                "background": "#FFFFFF", "border": "1px solid #CBD5E1",
                "borderRadius": "14px", "padding": "22px",
                "boxShadow": "0 4px 12px rgba(15,23,42,0.04)"
            }),

            html.Div([
                html.Div(
                    "EXCEL WORKBOOK",
                    style={
                        "fontSize": "11px", "fontWeight": "700",
                        "letterSpacing": "1.5px", "color": "#64748B"
                    }
                ),
                html.H3(
                    "Detailed data workbook",
                    style={"color": "#172554", "margin": "10px 0 6px"}
                ),
                html.P(
                    "Structured sheets for intern records, tasks and analysis.",
                    style={"color": "#64748B", "fontSize": "13px"}
                ),
                html.Button(
                    "Download Excel Workbook",
                    id="report-excel-button",
                    n_clicks=0,
                    style={
                        "background": "#0F9D78", "color": "#FFFFFF",
                        "border": "none", "borderRadius": "8px",
                        "padding": "12px 18px", "fontWeight": "700",
                        "cursor": "pointer", "marginTop": "8px"
                    }
                )
            ], style={
                "flex": "1", "minWidth": "260px",
                "background": "#FFFFFF", "border": "1px solid #CBD5E1",
                "borderRadius": "14px", "padding": "22px",
                "boxShadow": "0 4px 12px rgba(15,23,42,0.04)"
            })
        ], style={
            "display": "flex", "gap": "18px",
            "flexWrap": "wrap", "marginBottom": "22px"
        }),

        html.Div(
            id="report-export-note",
            children=(
                "Choose a data source and report type. "
                "Individual reports require an intern selection."
            ),
            style={
                "background": "#EFF4FF", "border": "1px solid #DCE5F2",
                "padding": "16px 18px", "borderRadius": "12px",
                "color": "#334155", "fontSize": "13px"
            }
        ),

        dcc.Download(id="report-pdf-download"),
        dcc.Download(id="report-excel-download")

    ],
    style={
        "padding": "30px", "background": "#F5F7FC",
        "minHeight": "100vh"
    }
)



# ============================================================
# NEXORA_PHASE56_CERTIFICATE_LAYOUT
# PHASE 5.6 — INTERNSHIP LIFECYCLE & CERTIFICATE MANAGEMENT
# ============================================================

certificate_tab_content = html.Div(
    [
        html.Div([
            html.Div(
                "INTERNSHIP LIFECYCLE / CERTIFICATE CONTROL",
                style={
                    "fontSize": "11px", "letterSpacing": "2px",
                    "color": "#64748B", "fontWeight": "700"
                }
            ),
            html.H1(
                "Certificate Management",
                style={
                    "fontSize": "30px", "margin": "8px 0",
                    "color": "#172554"
                }
            ),
            html.P(
                "Verify internship completion, generate certificates, "
                "and maintain an issuance record.",
                style={"color": "#64748B", "margin": "0"}
            )
        ], style={"marginBottom": "24px"}),

        html.Div([
            html.Div([
                html.Label("Data source", className="intern-label"),
                dcc.Dropdown(
                    id="certificate-source-selector",
                    options=[
                        {"label": "Demo Preview", "value": "DEMO"},
                        {"label": "Coordinator Workspace", "value": "WORKSPACE"}
                    ],
                    value="DEMO",
                    clearable=False
                )
            ], style={"flex": "1", "minWidth": "220px"}),

            html.Div([
                html.Label("Eligible intern", className="intern-label"),
                dcc.Dropdown(
                    id="certificate-intern-selector",
                    options=[],
                    value=None,
                    placeholder="Select an eligible intern...",
                    clearable=True
                )
            ], style={"flex": "2", "minWidth": "280px"})
        ], style={
            "display": "flex", "gap": "16px",
            "flexWrap": "wrap", "marginBottom": "18px"
        }),

        html.Div(
            id="certificate-eligibility-note",
            children="Loading certificate eligibility...",
            style={
                "background": "#EFF6FF",
                "border": "1px solid #BFDBFE",
                "padding": "16px 18px",
                "borderRadius": "12px",
                "color": "#1E3A8A",
                "fontSize": "13px",
                "marginBottom": "20px"
            }
        ),

        html.Div([
            html.H3(
                "Completion Eligibility",
                style={"color": "#172554", "marginTop": "0"}
            ),
            dash_table.DataTable(
                id="certificate-eligibility-table",
                columns=[
                    {"name": "Intern ID", "id": "intern_id"},
                    {"name": "Intern Name", "id": "intern_name"},
                    {"name": "Track", "id": "track"},
                    {"name": "Progress", "id": "progress"},
                    {"name": "Tasks Completed", "id": "tasks"}
                ],
                data=[],
                page_size=8,
                sort_action="native",
                style_table={"overflowX": "auto"},
                style_header={
                    "backgroundColor": "#172554",
                    "color": "white",
                    "fontWeight": "700",
                    "border": "none",
                    "padding": "12px"
                },
                style_cell={
                    "padding": "11px",
                    "fontFamily": "Arial",
                    "fontSize": "13px",
                    "textAlign": "left",
                    "borderBottom": "1px solid #E2E8F0",
                    "whiteSpace": "normal",
                    "height": "auto"
                },
                style_data_conditional=[
                    {
                        "if": {"row_index": "odd"},
                        "backgroundColor": "#F8FAFC"
                    }
                ]
            )
        ], style={
            "background": "#FFFFFF",
            "border": "1px solid #CBD5E1",
            "borderRadius": "14px",
            "padding": "22px",
            "marginBottom": "22px",
            "boxShadow": "0 4px 12px rgba(15,23,42,0.04)"
        }),

        html.Div([
            html.H3(
                "Certificate Details",
                style={"color": "#172554", "marginTop": "0"}
            ),
            html.P(
                "Enter the organization and authorized signatory details "
                "that should appear on the certificate.",
                style={"color": "#64748B", "fontSize": "13px"}
            ),

            html.Div([
                html.Div([
                    html.Label("Issuing organization", className="intern-label"),
                    dcc.Input(
                        id="certificate-organization",
                        type="text",
                        placeholder="Enter organization / program name",
                        style={
                            "width": "100%", "height": "48px", "padding": "12px 14px", "lineHeight": "22px", "fontSize": "14px", 
                            "border": "1px solid #CBD5E1",
                            "borderRadius": "8px",
                            "boxSizing": "border-box"
                        }
                    )
                ], style={"flex": "1", "minWidth": "240px"}),

                html.Div([
                    html.Label("Authorized signatory", className="intern-label"),
                    dcc.Input(
                        id="certificate-signatory",
                        type="text",
                        placeholder="Enter signatory name / designation",
                        style={
                            "width": "100%", "height": "48px", "padding": "12px 14px", "lineHeight": "22px", "fontSize": "14px", 
                            "border": "1px solid #CBD5E1",
                            "borderRadius": "8px",
                            "boxSizing": "border-box"
                        }
                    )
                ], style={"flex": "1", "minWidth": "240px"})
            ], style={
                "display": "flex", "gap": "16px",
                "flexWrap": "wrap", "marginBottom": "18px"
            }),

            html.Div([
                html.Button(
                    "Generate Certificate PDF",
                    id="certificate-generate-button",
                    n_clicks=0,
                    style={
                        "background": "#315EFB",
                        "color": "#FFFFFF",
                        "border": "none",
                        "padding": "13px 20px",
                        "borderRadius": "9px",
                        "fontWeight": "700",
                        "cursor": "pointer",
                        "marginRight": "10px"
                    }
                ),
                html.Button(
                    "Mark as Issued",
                    id="certificate-issue-button",
                    n_clicks=0,
                    style={
                        "background": "#0F9F75",
                        "color": "#FFFFFF",
                        "border": "none",
                        "padding": "13px 20px",
                        "borderRadius": "9px",
                        "fontWeight": "700",
                        "cursor": "pointer"
                    }
                )
            ]),

            html.Div(
                id="certificate-action-note",
                children="Select an eligible intern to begin.",
                style={
                    "marginTop": "16px",
                    "padding": "13px",
                    "background": "#F8FAFC",
                    "borderRadius": "8px",
                    "color": "#475569",
                    "fontSize": "13px"
                }
            ),

            dcc.Download(id="certificate-pdf-download")

        ], style={
            "background": "#FFFFFF",
            "border": "1px solid #CBD5E1",
            "borderRadius": "14px",
            "padding": "22px",
            "marginBottom": "22px",
            "boxShadow": "0 4px 12px rgba(15,23,42,0.04)"
        }),

        html.Div([
            html.H3(
                "Certificate History",
                style={"color": "#172554", "marginTop": "0"}
            ),
            html.P(
                "Persistent records are maintained for Coordinator Workspace "
                "certificates. Demo Preview certificates are not stored.",
                style={"color": "#64748B", "fontSize": "13px"}
            ),
            dash_table.DataTable(
                id="certificate-history-table",
                columns=[
                    {"name": "Certificate No.", "id": "certificate_no"},
                    {"name": "Intern ID", "id": "intern_id"},
                    {"name": "Organization", "id": "organization"},
                    {"name": "Status", "id": "status"},
                    {"name": "Generated At", "id": "generated_at"},
                    {"name": "Issued At", "id": "issued_at"}
                ],
                data=[],
                page_size=8,
                sort_action="native",
                style_table={"overflowX": "auto"},
                style_header={
                    "backgroundColor": "#172554",
                    "color": "white",
                    "fontWeight": "700",
                    "padding": "12px"
                },
                style_cell={
                    "padding": "10px",
                    "fontSize": "12px",
                    "textAlign": "left",
                    "borderBottom": "1px solid #E2E8F0",
                    "whiteSpace": "normal",
                    "height": "auto"
                }
            )
        ], style={
            "background": "#FFFFFF",
            "border": "1px solid #CBD5E1",
            "borderRadius": "14px",
            "padding": "22px",
            "boxShadow": "0 4px 12px rgba(15,23,42,0.04)"
        })

    ],
    style={
        "padding": "30px",
        "background": "#F5F7FC",
        "minHeight": "100vh"
    }
)


# ============================================================
# NEXORA PHASE 5.1 — SHARED APPLICATION SHELL
# ============================================================

# Extract the existing Overview main content.
# This preserves all original component IDs and callbacks.
overview_main_content = original_overview_layout.children.children[1]

overview_tab_content = html.Div(
    overview_main_content.children,
    className="overview-page-content"
)

intern_tab_content = html.Div(
    intern_explorer_layout.children,
    className="intern-explorer-page"
)


# ============================================================
# PHASE 5.9 — WORKSPACE TASK MANAGEMENT UI
# ============================================================

task_tab_content = html.Div(
    [
        html.Div(
            [
                html.H2(
                    "Workspace Task Management",
                    style={"color": "#14213D", "marginBottom": "6px"}
                ),
                html.P(
                    "Assign, monitor and manage internship tasks in your "
                    "Coordinator Workspace.",
                    style={"color": "#64748B", "marginTop": "0"}
                ),
                html.Div(
                    [
                        html.Strong("WORKSPACE MODE  "),
                        "Persistent task records. Demo Preview data is "
                        "read-only and is not modified here."
                    ],
                    style={
                        "background": "#EFF6FF",
                        "border": "1px solid #BFDBFE",
                        "color": "#1E40AF",
                        "padding": "12px 15px",
                        "borderRadius": "10px",
                        "marginBottom": "22px"
                    }
                )
            ]
        ),

        # KPI overview
        html.Div(
            [
                html.Div([
                    html.P("TOTAL TASKS", className="task-kpi-label"),
                    html.H2("0", id="task-kpi-total")
                ], className="task-kpi-card"),

                html.Div([
                    html.P("COMPLETED", className="task-kpi-label"),
                    html.H2("0", id="task-kpi-completed")
                ], className="task-kpi-card"),

                html.Div([
                    html.P("IN PROGRESS", className="task-kpi-label"),
                    html.H2("0", id="task-kpi-progress")
                ], className="task-kpi-card"),

                html.Div([
                    html.P("OVERDUE", className="task-kpi-label"),
                    html.H2("0", id="task-kpi-overdue")
                ], className="task-kpi-card")
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "repeat(4, minmax(0, 1fr))",
                "gap": "14px",
                "marginBottom": "22px"
            }
        ),

        html.Div(
            id="task-workspace-note",
            style={
                "padding": "0",
                "background": "transparent",
                "border": "none",
                "borderRadius": "0",
                "color": "#64748B",
                "marginBottom": "14px"
            }
        ),

        # Assignment form
        html.Div(
            [
                html.H3(
                    "Assign / Edit Task",
                    style={"color": "#14213D", "marginTop": "0"}
                ),

                dcc.Store(id="task-edit-id", data=None),

                html.Div([
                    html.Label("Assign to Intern"),
                    dcc.Dropdown(
                        id="task-intern-selector",
                        options=[],
                        placeholder="Select a Workspace intern...",
                        clearable=True
                    )
                ], style={"marginBottom": "14px"}),

                html.Div([
                    html.Div([
                        html.Label("Task Name"),
                        dcc.Input(
                            id="task-name",
                            type="text",
                            placeholder="Enter task title",
                            maxLength=200,
                            style={"width": "100%", "padding": "11px"}
                        )
                    ], style={"flex": "2"}),

                    html.Div([
                        html.Label("Week Number"),
                        dcc.Input(
                            id="task-week",
                            type="number",
                            min=1,
                            max=104,
                            step=1,
                            value=1,
                            style={"width": "100%", "padding": "11px"}
                        )
                    ], style={"flex": "1"})
                ], style={
                    "display": "flex",
                    "gap": "14px",
                    "marginBottom": "14px"
                }),

                html.Div([
                    html.Div([
                        html.Label("Assigned Date"),
                        dcc.Input(
                            id="task-assigned-date",
                            type="date",
                            style={"width": "100%", "padding": "10px"}
                        )
                    ], style={"flex": "1"}),

                    html.Div([
                        html.Label("Due Date"),
                        dcc.Input(
                            id="task-due-date",
                            type="date",
                            style={"width": "100%", "padding": "10px"}
                        )
                    ], style={"flex": "1"}),

                    html.Div([
                        html.Label("Completion Date"),
                        dcc.Input(
                            id="task-completion-date",
                            type="date",
                            style={"width": "100%", "padding": "10px"}
                        )
                    ], style={"flex": "1"})
                ], style={
                    "display": "flex",
                    "gap": "14px",
                    "marginBottom": "14px"
                }),

                html.Div([
                    html.Label("Task Status"),
                    dcc.Dropdown(
                        id="task-status",
                        options=[
                            {"label": "Not Started", "value": "Not Started"},
                            {"label": "In Progress", "value": "In Progress"},
                            {"label": "Completed", "value": "Completed"}
                        ],
                        value="Not Started",
                        clearable=False
                    )
                ], style={"marginBottom": "18px"}),

                html.Div([
                    html.Button(
                        "Save Task",
                        id="task-save-button",
                        n_clicks=0,
                        style={
                            "background": "#2563EB",
                            "color": "white",
                            "border": "none",
                            "padding": "11px 22px",
                            "borderRadius": "8px",
                            "fontWeight": "600",
                            "cursor": "pointer"
                        }
                    ),
                    html.Button(
                        "Clear Form",
                        id="task-clear-button",
                        n_clicks=0,
                        style={
                            "background": "#E2E8F0",
                            "color": "#334155",
                            "border": "none",
                            "padding": "11px 22px",
                            "borderRadius": "8px",
                            "fontWeight": "600",
                            "cursor": "pointer",
                            "marginLeft": "10px"
                        }
                    )
                ]),

                html.Div(
                    id="task-action-message",
                    style={
                        "marginTop": "14px",
                        "fontWeight": "600",
                        "color": "#334155"
                    }
                )
            ],
            style={
                "background": "#FFFFFF",
                "border": "1px solid #E2E8F0",
                "borderRadius": "14px",
                "padding": "22px",
                "marginBottom": "22px",
                "boxShadow": "0 3px 10px rgba(15,23,42,0.04)"
            }
        ),

        # Task register
        html.Div(
            [
                html.H3(
                    "Task Register",
                    style={"color": "#14213D", "marginTop": "0"}
                ),

                html.Div([
                    dcc.Input(
                        id="task-search",
                        type="text",
                        placeholder="Search task, intern or track...",
                        style={
                            "width": "100%",
                            "padding": "11px",
                            "border": "1px solid #CBD5E1",
                            "borderRadius": "8px"
                        }
                    ),
                    dcc.Dropdown(
                        id="task-status-filter",
                        options=[
                            {"label": "All Statuses", "value": "ALL"},
                            {"label": "Not Started", "value": "Not Started"},
                            {"label": "In Progress", "value": "In Progress"},
                            {"label": "Completed", "value": "Completed"}
                        ],
                        value="ALL",
                        clearable=False
                    )
                ], style={
                    "display": "grid",
                    "gridTemplateColumns": "2fr 1fr",
                    "gap": "12px",
                    "marginBottom": "16px"
                }),

                dash_table.DataTable(
                    id="task-table",
                    columns=[
                        {"name": "Task ID", "id": "task_id"},
                        {"name": "Intern", "id": "intern_name"},
                        {"name": "Task", "id": "task_name"},
                        {"name": "Track", "id": "track"},
                        {"name": "Week", "id": "week_number"},
                        {"name": "Assigned", "id": "assigned_date"},
                        {"name": "Due", "id": "due_date"},
                        {"name": "Completed", "id": "completion_date"},
                        {"name": "Status", "id": "task_status"},
                        {"name": "Submission", "id": "submission_status"}
                    ],
                    data=[],
                    row_selectable="single",
                    selected_rows=[],
                    page_size=10,
                    sort_action="native",
                    filter_action="none",
                    style_table={"overflowX": "auto"},
                    style_cell={
                        "textAlign": "left",
                        "padding": "10px",
                        "fontSize": "12px",
                        "minWidth": "90px",
                        "maxWidth": "220px",
                        "whiteSpace": "normal",
                        "height": "auto"
                    },
                    style_header={
                        "backgroundColor": "#F1F5F9",
                        "fontWeight": "700",
                        "color": "#334155",
                        "border": "1px solid #E2E8F0"
                    },
                    style_data={
                        "border": "1px solid #E2E8F0",
                        "color": "#334155"
                    }
                ),

                html.Div(
                    id="task-empty-state",
                    children="No tasks recorded in Coordinator Workspace yet.",
                    style={
                        "display": "block",
                        "padding": "18px",
                        "textAlign": "center",
                        "color": "#64748B",
                        "background": "#F8FAFC",
                        "border": "1px dashed #CBD5E1",
                        "borderRadius": "10px",
                        "fontSize": "13px",
                        "marginTop": "12px"
                    }
                ),

                html.Div([
                    html.Button(
                        "Delete Selected Task",
                        id="task-delete-button",
                        n_clicks=0,
                        style={
                            "background": "#DC2626",
                            "color": "white",
                            "border": "none",
                            "padding": "10px 18px",
                            "borderRadius": "8px",
                            "fontWeight": "600",
                            "cursor": "pointer",
                            "marginTop": "16px"
                        }
                    ),
                    dcc.ConfirmDialog(
                        id="task-delete-confirm",
                        message=(
                            "Are you sure you want to delete this task? "
                            "The intern's task metrics will be recalculated."
                        )
                    )
                ])
            ],
            style={
                "background": "#FFFFFF",
                "border": "1px solid #E2E8F0",
                "borderRadius": "14px",
                "padding": "22px",
                "boxShadow": "0 3px 10px rgba(15,23,42,0.04)"
            }
        )
    ],
    style={
        "padding": "28px",
        "background": "#F5F7FC",
        "minHeight": "100vh"
    }
)



# ============================================================
# PHASE 5.10 — DATA IMPORT & ONBOARDING
# ============================================================

import_tab_content = html.Div(
    [
        html.Div(
            [
                html.H2(
                    "Data Import & Onboarding",
                    style={"color": COLORS["text"], "marginBottom": "6px"}
                ),
                html.P(
                    "Import intern and task records safely into your Workspace.",
                    style={"color": COLORS["muted"], "marginTop": "0"}
                )
            ],
            style={"marginBottom": "22px"}
        ),

        html.Div(
            [
                html.Div(
                    [
                        html.Label(
                            "1. Select dataset",
                            style={"fontWeight": "600", "color": COLORS["text"]}
                        ),
                        dcc.Dropdown(
                            id="import-dataset",
                            options=[
                                {"label": "Interns", "value": "interns"},
                                {"label": "Tasks", "value": "tasks"}
                            ],
                            value="interns",
                            clearable=False,
                            style={"marginTop": "8px"}
                        )
                    ],
                    style={"flex": "1", "minWidth": "220px"}
                ),

                html.Div(
                    [
                        html.Label(
                            "2. Upload CSV or Excel",
                            style={"fontWeight": "600", "color": COLORS["text"]}
                        ),
                        dcc.Upload(
                            id="import-upload",
                            children=html.Div([
                                html.Span("Drag and drop or "),
                                html.A("browse files", style={"color": COLORS["blue"]}),
                                html.Div(
                                    "Supported formats: CSV, XLSX, XLS",
                                    style={
                                        "fontSize": "12px",
                                        "color": COLORS["muted"],
                                        "marginTop": "6px"
                                    }
                                )
                            ]),
                            accept=".csv,.xlsx,.xls",
                            multiple=False,
                            style={
                                "marginTop": "8px",
                                "padding": "22px",
                                "border": "2px dashed #CBD5E1",
                                "borderRadius": "12px",
                                "background": "#F8FAFC",
                                "textAlign": "center",
                                "cursor": "pointer"
                            }
                        )
                    ],
                    style={"flex": "2", "minWidth": "260px"}
                )
            ],
            style={
                "display": "flex",
                "gap": "18px",
                "flexWrap": "wrap",
                "background": "#FFFFFF",
                "padding": "22px",
                "border": "1px solid #E2E8F0",
                "borderRadius": "14px",
                "marginBottom": "18px"
            }
        ),

        html.Div(
            [
                html.Button(
                    "Preview & Validate",
                    id="import-preview-button",
                    n_clicks=0,
                    style={
                        "background": COLORS["blue"],
                        "color": "#FFFFFF",
                        "border": "none",
                        "borderRadius": "9px",
                        "padding": "11px 20px",
                        "fontWeight": "600",
                        "cursor": "pointer"
                    }
                ),
                html.Span(
                    id="import-file-name",
                    style={"marginLeft": "14px", "color": COLORS["muted"]}
                )
            ],
            style={"marginBottom": "20px"}
        ),

        dcc.Store(id="import-preview-store"),

        html.Div(
            id="import-preview-summary",
            style={"marginBottom": "16px"}
        ),

        html.Div(
            [
                html.H3("Data Preview", style={"color": COLORS["text"]}),
                dash_table.DataTable(
                    id="import-preview-table",
                    data=[],
                    columns=[],
                    page_size=8,
                    sort_action="native",
                    style_table={"overflowX": "auto"},
                    style_cell={
                        "fontFamily": "Inter, Arial",
                        "fontSize": "12px",
                        "padding": "9px",
                        "textAlign": "left",
                        "minWidth": "110px",
                        "maxWidth": "220px",
                        "whiteSpace": "normal"
                    },
                    style_header={
                        "backgroundColor": "#F1F5F9",
                        "fontWeight": "600"
                    }
                )
            ],
            style={
                "background": "#FFFFFF",
                "padding": "18px",
                "border": "1px solid #E2E8F0",
                "borderRadius": "14px",
                "marginBottom": "18px"
            }
        ),

        html.Div(
            [
                html.H3("Validation Errors & Duplicates",
                        style={"color": COLORS["text"]}),
                dash_table.DataTable(
                    id="import-error-table",
                    data=[],
                    columns=[],
                    page_size=8,
                    style_table={"overflowX": "auto"},
                    style_cell={
                        "fontFamily": "Inter, Arial",
                        "fontSize": "12px",
                        "padding": "9px",
                        "textAlign": "left",
                        "whiteSpace": "normal"
                    },
                    style_data_conditional=[
                        {
                            "if": {"column_id": "message"},
                            "color": "#B91C1C"
                        }
                    ]
                )
            ],
            style={
                "background": "#FFFFFF",
                "padding": "18px",
                "border": "1px solid #E2E8F0",
                "borderRadius": "14px",
                "marginBottom": "18px"
            }
        ),

        html.Div(
            [
                html.Button(
                    "Import Validated Records to Workspace",
                    id="import-commit-button",
                    n_clicks=0,
                    disabled=True,
                    style={
                        "background": "#0F9D78",
                        "color": "#FFFFFF",
                        "border": "none",
                        "borderRadius": "9px",
                        "padding": "12px 20px",
                        "fontWeight": "600",
                        "cursor": "pointer"
                    }
                ),
                html.Div(
                    id="import-result",
                    style={"marginTop": "14px", "fontWeight": "600"}
                )
            ],
            style={
                "background": "#FFFFFF",
                "padding": "20px",
                "border": "1px solid #E2E8F0",
                "borderRadius": "14px"
            }
        )
    ],
    style={"padding": "24px", "background": "#F5F7FC"}
)


# One persistent sidebar shared by both pages.
app.layout = dmc.MantineProvider(
    html.Div(
        [
            sidebar,
            html.Main(
                [
                    dcc.Tabs(
                        id="nexora-main-tabs",
                        value="overview",
                        children=[
                            dcc.Tab(
                                label="Executive Overview",
                                value="overview",
                                children=overview_tab_content
                            ),
                            dcc.Tab(
                                label="Intern Explorer",
                                value="interns",
                                children=intern_tab_content
                            ),
                            dcc.Tab(
                                label="Task Management",
                                value="tasks",
                                children=task_tab_content
                            ),
                            dcc.Tab(
                                label="Certificate Management",
                                value="certificates",
                                children=certificate_tab_content
                            ),
                            dcc.Tab(
                                label="Reports & Exports",
                                value="reports",
                                children=reports_tab_content
                            ),
                            dcc.Tab(
                                label="Data Import",
                                value="import",
                                children=import_tab_content
                            )
                        ]
                    )
                ],
                className="main-content"
            )
        ],
        className="app-shell"
    )
)




# ============================================================
# NEXORA_PHASE54_PERFORMANCE_CALLBACKS
# PHASE 5.4 — INDIVIDUAL PERFORMANCE INTELLIGENCE
# ============================================================

@app.callback(
    Output("performance-intern-selector", "options"),
    Output("performance-intern-selector", "value"),
    Input("source-filter", "value")
)
def populate_performance_interns(source):
    interns, tasks = load_workspace_data(source or "WORKSPACE")

    if interns is None or interns.empty:
        return [], None

    options = []
    for _, row in interns.iterrows():
        intern_id = str(row.get("intern_id", ""))
        intern_name = str(row.get("intern_name", intern_id))

        if intern_id:
            options.append({
                "label": f"{intern_name} ({intern_id})",
                "value": intern_id
            })

    current_value = options[0]["value"] if options else None
    return options, current_value


@app.callback(
    Output("intern-performance-note", "children"),
    Output("intern-performance-kpis", "children"),
    Output("intern-weekly-chart", "figure"),
    Output("intern-task-status-chart", "figure"),
    Output("intern-performance-insights", "children"),
    Input("performance-intern-selector", "value"),
    Input("source-filter", "value")
)
def update_intern_performance(intern_id, source):
    import plotly.graph_objects as go

    empty_figure = go.Figure()
    empty_figure.update_layout(
        template="plotly_white",
        annotations=[{
            "text": "No task history available",
            "showarrow": False,
            "xref": "paper", "yref": "paper",
            "x": 0.5, "y": 0.5
        }],
        height=300
    )

    if not intern_id:
        return (
            "Select an intern to view performance.",
            [],
            empty_figure,
            empty_figure,
            []
        )

    interns, tasks = load_workspace_data(source or "WORKSPACE")

    if interns is None or interns.empty:
        return (
            "No intern records are available in this source.",
            [],
            empty_figure,
            empty_figure,
            []
        )

    selected = interns[
        interns["intern_id"].astype(str) == str(intern_id)
    ]

    if selected.empty:
        return (
            "Selected intern is not available in the current source.",
            [],
            empty_figure,
            empty_figure,
            []
        )

    intern = selected.iloc[0]

    if tasks is None or tasks.empty:
        intern_tasks = pd.DataFrame()
    else:
        intern_tasks = tasks[
            tasks["intern_id"].astype(str) == str(intern_id)
        ].copy()

    def number(value):
        try:
            if pd.isna(value):
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    total = len(intern_tasks)

    if total:
        completed = int(
            (intern_tasks["task_status"] == "Completed").sum()
        )
        on_time = int(
            (intern_tasks["submission_status"] == "On Time").sum()
        )
        late = int(
            (intern_tasks["submission_status"] == "Late").sum()
        )
        pending = int(
            (intern_tasks["submission_status"] == "Pending").sum()
        )
        submitted = on_time + late
        on_time_rate = (
            round(on_time / submitted * 100, 1)
            if submitted else 0
        )
    else:
        completed = on_time = late = pending = 0
        submitted = 0
        on_time_rate = 0

    progress = number(intern.get("progress_percentage", 0))
    score = number(intern.get("performance_score", 0))

    def make_metric(label, value, accent):
        return html.Div([
            html.Div(
                label,
                style={"fontSize": "13px", "color": "#64748B"}
            ),
            html.Div(
                value,
                style={
                    "fontSize": "25px", "fontWeight": "700",
                    "color": accent, "marginTop": "7px"
                }
            )
        ], style={
            "background": "#F8FAFC",
            "border": "1px solid #E2E8F0",
            "borderLeft": f"4px solid {accent}",
            "borderRadius": "10px",
            "padding": "16px"
        })

    kpis = [
        make_metric("Total Tasks", str(total), "#2563EB"),
        make_metric("Completed Tasks", str(completed), "#059669"),
        make_metric(
            "On-time Submission Rate",
            f"{on_time_rate}%" if submitted else "N/A",
            "#0891B2"
        ),
        make_metric("Recorded Progress", f"{progress:.1f}%", "#D97706"),
        make_metric("Performance Score", f"{score:.1f}/100", "#4F46E5")
    ]

    note = html.Div(
        f"Viewing {intern.get('intern_name', intern_id)} "
        f"({intern_id}) — "
        f"{'Demo Preview' if source == 'DEMO' else 'Coordinator Workspace'}",
        style={
            "background": "#EFF6FF",
            "border": "1px solid #BFDBFE",
            "padding": "12px",
            "borderRadius": "8px",
            "color": "#1E40AF"
        }
    )

    if total == 0:
        note = html.Div([
            note,
            html.P(
                "No task history is recorded for this intern. "
                "Assign initial tasks to begin performance tracking.",
                style={"marginBottom": "0"}
            )
        ])

        return (
            note,
            kpis,
            empty_figure,
            empty_figure,
            html.Div(
                "Insufficient task data for performance insights.",
                style={"color": "#64748B"}
            )
        )

    # Weekly task history
    if "week_number" in intern_tasks.columns:
        intern_tasks["week_number"] = pd.to_numeric(
            intern_tasks["week_number"], errors="coerce"
        )
        weekly = (
            intern_tasks.groupby(
                ["week_number", "task_status"]
            ).size().reset_index(name="count")
        )

        weekly_fig = go.Figure()
        for status in ["Completed", "In Progress", "Not Started"]:
            subset = weekly[weekly["task_status"] == status]
            weekly_fig.add_trace(go.Bar(
                x=subset["week_number"],
                y=subset["count"],
                name=status
            ))

        weekly_fig.update_layout(
            barmode="stack",
            template="plotly_white",
            height=330,
            xaxis_title="Internship Week",
            yaxis_title="Number of Tasks",
            legend_title="Task Status",
            margin={"l": 35, "r": 15, "t": 25, "b": 45}
        )
    else:
        weekly_fig = empty_figure

    # Task status distribution
    status_counts = (
        intern_tasks["task_status"]
        .fillna("Unknown")
        .value_counts()
    )

    status_fig = go.Figure(data=[go.Pie(
        labels=status_counts.index.tolist(),
        values=status_counts.values.tolist(),
        hole=0.62,
        textinfo="label+value"
    )])

    status_fig.update_layout(
        template="plotly_white",
        height=330,
        showlegend=True,
        margin={"l": 15, "r": 15, "t": 25, "b": 25}
    )

    # Evidence-based insights
    insights = []

    insights.append(html.Li(
        f"{completed} of {total} assigned tasks are completed."
    ))

    if submitted:
        insights.append(html.Li(
            f"On-time submission rate is {on_time_rate}% "
            f"across {submitted} submitted tasks."
        ))

    if late:
        insights.append(html.Li(
            f"{late} task submissions are recorded as late."
        ))

    if pending:
        insights.append(html.Li(
            f"{pending} tasks have pending submission status."
        ))

    if progress >= 80:
        progress_text = "Recorded progress is in the higher range."
    elif progress >= 50:
        progress_text = "Recorded progress indicates moderate completion."
    else:
        progress_text = "Recorded progress is below 50%; review task progress."

    insights.append(html.Li(progress_text))

    return (
        note,
        kpis,
        weekly_fig,
        status_fig,
        html.Div([
            html.H4("Performance Observations"),
            html.Ul(insights)
        ], style={
            "background": "#F8FAFC",
            "border": "1px solid #E2E8F0",
            "borderRadius": "10px",
            "padding": "16px"
        })
    )

# ============================================================
# END PHASE 5.4
# ============================================================


@app.callback(
    Output("intern-table", "data"),
    Input("intern-search", "value"),
    Input("intern-track-filter", "value"),
    Input("intern-status-filter", "value"),
    Input("intern-message", "children")
)
def refresh_intern_table(search, track, status, message):
    frame = intern_backend.get_interns(
        search=search or "",
        track=track or "ALL",
        status=status or "ALL"
    )
    if frame.empty:
        return []
    frame = frame.astype(object).where(frame.notna(), None)
    return frame.to_dict("records")


@app.callback(
    Output("ie-id", "value"),
    Output("ie-name", "value"),
    Output("ie-track", "value"),
    Output("ie-joining", "value"),
    Output("ie-duration", "value"),
    Output("ie-weeks", "value"),
    Output("ie-end-date", "value"),
    Output("ie-mode", "value"),
    Output("ie-assigned", "value"),
    Output("ie-completed", "value"),
    Output("ie-progress", "value"),
    Output("ie-ontime", "value"),
    Output("ie-score", "value"),
    Output("ie-status", "value"),
    Output("ie-category", "value"),
    Output("ie-active", "value"),
    Input("intern-table", "selected_rows"),
    State("intern-table", "data"),
    prevent_initial_call=True
)
def load_selected_intern(selected_rows, rows):
    if not selected_rows or not rows:
        return (no_update,) * 16
    row = rows[selected_rows[0]]
    return (
        row.get("intern_id"), row.get("intern_name"), row.get("track"),
        row.get("joining_date"), row.get("internship_duration"),
        row.get("duration_weeks", 0), row.get("internship_end_date"),
        row.get("internship_mode") or "Not Set",
        row.get("assigned_tasks", 0), row.get("completed_tasks", 0),
        row.get("progress_percentage", 0), row.get("on_time_rate", 0),
        row.get("performance_score"), row.get("internship_status") or "Not Set",
        row.get("performance_category") or "Not Set", row.get("is_active", 1)
    )


@app.callback(
    Output("intern-delete-confirm", "displayed"),
    Input("intern-delete", "n_clicks"),
    prevent_initial_call=True
)
def ask_delete_confirmation(clicks):
    return bool(clicks)


@app.callback(
    Output("intern-message", "children"),
    Input("intern-save", "n_clicks"),
    Input("intern-delete-confirm", "submit_n_clicks"),
    State("ie-id", "value"),
    State("ie-name", "value"),
    State("ie-track", "value"),
    State("ie-joining", "value"),
    State("ie-duration", "value"),
    State("ie-weeks", "value"),
    State("ie-end-date", "value"),
    State("ie-mode", "value"),
    State("ie-assigned", "value"),
    State("ie-completed", "value"),
    State("ie-progress", "value"),
    State("ie-ontime", "value"),
    State("ie-score", "value"),
    State("ie-status", "value"),
    State("ie-category", "value"),
    State("ie-active", "value"),
    State("intern-table", "selected_rows"),
    State("intern-table", "data"),
    prevent_initial_call=True
)
def process_intern_action(
    save_clicks, delete_clicks,
    intern_id, name, track, joining, duration, weeks, end_date,
    mode, assigned, completed, progress, ontime, score,
    status, category, active, selected_rows, rows
):
    if ctx.triggered_id == "intern-save":
        data = {
            "intern_id": intern_id,
            "intern_name": name,
            "track": track,
            "joining_date": joining,
            "internship_duration": duration,
            "duration_weeks": weeks,
            "internship_end_date": end_date,
            "internship_mode": mode or "Not Set",
            "assigned_tasks": assigned,
            "completed_tasks": completed,
            "progress_percentage": progress,
            "on_time_rate": ontime,
            "performance_score": score,
            "internship_status": status or "Not Set",
            "performance_category": category or "Not Set",
            "is_active": active
        }
        result = intern_backend.save_intern(data)
        if result["success"]:
            return f"SUCCESS: {result['action']} intern {result['intern_id']}"
        return "VALIDATION: " + " ".join(result["errors"])

    if ctx.triggered_id == "intern-delete-confirm":
        if not selected_rows or not rows:
            return "Select an intern record before deleting."
        selected = rows[selected_rows[0]]
        result = intern_backend.delete_intern(
            selected["intern_id"], confirm=True
        )
        if result["success"]:
            return f"SUCCESS: Deleted intern {result['intern_id']} and linked tasks."
        return "DELETE FAILED: " + " ".join(result.get("errors", []))

    return ""


@app.callback(
    Output("track-filter", "options"),
    Output("track-filter", "value"),
    Output("status-filter", "options"),
    Output("status-filter", "value"),
    Input("source-filter", "value")
)
def update_filter_options(source):
    interns, tasks = load_workspace_data(source)

    tracks = (
        sorted(interns["track"].dropna().astype(str).unique())
        if "track" in interns.columns else []
    )

    statuses = (
        sorted(interns["internship_status"].dropna().astype(str).unique())
        if "internship_status" in interns.columns else []
    )

    track_options = (
        [{"label": "All tracks", "value": "ALL"}] +
        [{"label": t, "value": t} for t in tracks]
    )

    status_options = (
        [{"label": "All statuses", "value": "ALL"}] +
        [{"label": s, "value": s} for s in statuses]
    )

    return track_options, "ALL", status_options, "ALL"


@app.callback(
    Output("kpi-container", "children"),
    Output("record-summary", "children"),
    Output("status-chart", "figure"),
    Output("track-chart", "figure"),
    Output("activity-chart", "figure"),
    Output("source-badge", "children"),
    Output("source-note", "children"),
    Input("track-filter", "value"),
    Input("status-filter", "value"),
    Input("source-filter", "value")
)
def update_dashboard(selected_track, selected_status, source):

    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    interns, tasks = load_workspace_data(source)

    filtered_interns = interns.copy()
    filtered_tasks = tasks.copy()

    if selected_track and selected_track != "ALL":
        if "track" in filtered_interns.columns:
            filtered_interns = filtered_interns[
                filtered_interns["track"].astype(str) == selected_track
            ]

        if "track" in filtered_tasks.columns:
            filtered_tasks = filtered_tasks[
                filtered_tasks["track"].astype(str) == selected_track
            ]

    if selected_status and selected_status != "ALL":
        if "internship_status" in filtered_interns.columns:
            filtered_interns = filtered_interns[
                filtered_interns["internship_status"].astype(str)
                == selected_status
            ]

        # Align task analytics with the selected intern cohort.
        if "intern_id" in filtered_interns.columns and "intern_id" in filtered_tasks.columns:
            allowed_intern_ids = set(
                filtered_interns["intern_id"].astype(str).str.strip()
            )
            filtered_tasks = filtered_tasks[
                filtered_tasks["intern_id"].astype(str).str.strip().isin(allowed_intern_ids)
            ]

    intern_total = len(filtered_interns)
    task_total = len(filtered_tasks)

    # ---------------- KPI CALCULATIONS ----------------

    if "internship_status" in filtered_interns.columns:
        completed = (
            filtered_interns["internship_status"]
            .astype(str).str.strip().str.lower()
            .eq("completed").sum()
        )
    else:
        completed = 0

    avg_progress = 0
    if "progress_percentage" in filtered_interns.columns and intern_total:
        progress_values = pd.to_numeric(
            filtered_interns["progress_percentage"],
            errors="coerce"
        )
        avg_progress = progress_values.mean()
        if pd.isna(avg_progress):
            avg_progress = 0

    on_time = 0
    if "submission_status" in filtered_tasks.columns and task_total:
        on_time_count = (
            filtered_tasks["submission_status"]
            .astype(str).str.strip().str.lower()
            .eq("on time").sum()
        )
        on_time = (on_time_count / task_total) * 100

    source_label = (
        "DEMO PREVIEW" if source == "DEMO"
        else "COORDINATOR WORKSPACE"
    )

    note = (
        "Sample records · Not coordinator-verified"
        if source == "DEMO"
        else "Operational records · Coordinator-managed"
    )

    kpis = [
        metric_card(
            "TOTAL INTERNS",
            f"{intern_total:,}",
            "Records in current selection",
            "blue"
        ),
        metric_card(
            "COMPLETED INTERNS",
            f"{completed:,}",
            "Based on recorded internship status",
            "green"
        ),
        metric_card(
            "AVERAGE PROGRESS",
            f"{avg_progress:.1f}%",
            "Average recorded progress",
            "purple"
        ),
        metric_card(
            "TOTAL TASKS",
            f"{task_total:,}",
            "Tasks in selected track",
            "cyan"
        ),
        metric_card(
            "ON-TIME SUBMISSIONS",
            f"{on_time:.1f}%",
            "Based on recorded submissions",
            "orange"
        ),
    ]

    summary = (
        f"Showing {intern_total:,} interns and {task_total:,} tasks "
        f"from {source_label.lower()}."
    )

    # ---------------- STATUS DONUT ----------------

    status_colors = {
        "In Progress": "#2563EB",
        "Completed": "#10B981",
        "Onboarding": "#06B6D4",
        "At Risk": "#F59E0B",
        "Incomplete": "#F59E0B",
        "Not Started": "#94A3B8",
        "Not specified": "#64748B",
    }

    if intern_total and "internship_status" in filtered_interns.columns:

        status_data = (
            filtered_interns["internship_status"]
            .fillna("Not specified")
            .astype(str)
            .value_counts()
            .rename_axis("Status")
            .reset_index(name="Interns")
        )

        colors = [
            status_colors.get(status, "#64748B")
            for status in status_data["Status"]
        ]

        status_fig = go.Figure(
            data=[
                go.Pie(
                    labels=status_data["Status"],
                    values=status_data["Interns"],
                    hole=0.70,
                    sort=False,
                    marker=dict(
                        colors=colors,
                        line=dict(color="#FFFFFF", width=3)
                    ),
                    textposition="inside",
                    textinfo="percent",
                    textfont=dict(
                        color="#FFFFFF",
                        size=12
                    ),
                    hovertemplate=(
                        "<b>%{label}</b><br>"
                        "Interns: %{value:,}<br>"
                        "Share: %{percent}"
                        "<extra></extra>"
                    )
                )
            ]
        )

        status_fig.add_annotation(
            x=0.5,
            y=0.5,
            text=(
                f"<b>{intern_total:,}</b>"
                "<br><span style='font-size:11px'>TOTAL INTERNS</span>"
            ),
            showarrow=False,
            font=dict(
                size=22,
                color="#172554",
                family="Arial"
            )
        )

    else:
        status_fig = go.Figure()
        status_fig.add_annotation(
            text="No internship records available",
            showarrow=False,
            font=dict(color="#64748B", size=13)
        )

    status_fig = make_chart_layout(status_fig)
    status_fig.update_layout(
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.12,
            xanchor="center",
            x=0.5,
            font=dict(size=10)
        ),
        margin=dict(l=10, r=10, t=20, b=45),
        height=310
    )

    # ---------------- TRACK PERFORMANCE ----------------

    if intern_total and "track" in filtered_interns.columns:

        track_source = filtered_interns.copy()
        track_source["track"] = (
            track_source["track"]
            .fillna("Unspecified")
            .astype(str)
        )

        aggregations = {
            "Interns": ("track", "size")
        }

        if "internship_status" in track_source.columns:
            track_source["_completed"] = (
                track_source["internship_status"]
                .astype(str).str.strip().str.lower()
                .eq("completed").astype(int)
            )
            aggregations["Completed"] = ("_completed", "sum")

        track_data = (
            track_source.groupby("track", dropna=False)
            .agg(**aggregations)
            .reset_index()
        )

        if "Completed" in track_data.columns:
            track_data["Completion Rate"] = (
                track_data["Completed"]
                / track_data["Interns"].replace(0, 1)
            ) * 100
        else:
            track_data["Completion Rate"] = 0

        track_data = (
            track_data.sort_values("Interns", ascending=False)
            .head(10)
            .sort_values("Interns", ascending=True)
        )

        track_fig = make_subplots(specs=[[{"secondary_y": True}]])

        track_fig.add_trace(
            go.Bar(
                x=track_data["track"],
                y=track_data["Interns"],
                name="Interns",
                marker=dict(
                    color="#2563EB",
                    line=dict(color="#1D4ED8", width=0.5)
                ),
                text=track_data["Interns"],
                textposition="outside",
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Interns: %{y:,}<extra></extra>"
                )
            ),
            secondary_y=False
        )

        track_fig.add_trace(
            go.Scatter(
                x=track_data["track"],
                y=track_data["Completion Rate"],
                name="Completed interns (%)",
                mode="lines+markers",
                line=dict(color="#10B981", width=3),
                marker=dict(
                    size=9,
                    color="#10B981",
                    line=dict(color="#FFFFFF", width=2)
                ),
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Completed: %{y:.1f}%<extra></extra>"
                )
            ),
            secondary_y=True
        )

        track_fig.update_yaxes(
            title_text="Number of interns",
            rangemode="tozero",
            secondary_y=False
        )
        track_fig.update_yaxes(
            title_text="Completion rate (%)",
            range=[0, 100],
            showgrid=False,
            secondary_y=True
        )

        track_fig.update_xaxes(
            tickangle=-25,
            tickfont=dict(size=10)
        )

    else:
        track_fig = go.Figure()
        track_fig.add_annotation(
            text="No track records available",
            showarrow=False
        )

    track_fig = make_chart_layout(track_fig)
    track_fig.update_layout(
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=10)
        ),
        xaxis_title="Internship track",
        margin=dict(l=15, r=20, t=45, b=85),
        height=360,
        bargap=0.35
    )

    # ---------------- WEEKLY TASK ACTIVITY ----------------

    if task_total and "assigned_date" in filtered_tasks.columns:

        activity_data = filtered_tasks.copy()

        activity_data["assigned_date"] = pd.to_datetime(
            activity_data["assigned_date"],
            errors="coerce"
        )

        activity_data = activity_data.dropna(
            subset=["assigned_date"]
        )

        if not activity_data.empty:

            activity_data["Week Start"] = (
                activity_data["assigned_date"]
                .dt.to_period("W")
                .apply(lambda period: period.start_time)
            )

            activity_data["On Time Flag"] = 0

            if "submission_status" in activity_data.columns:
                activity_data["On Time Flag"] = (
                    activity_data["submission_status"]
                    .astype(str).str.strip().str.lower()
                    .eq("on time").astype(int)
                )

            weekly = (
                activity_data.groupby("Week Start")
                .agg(
                    Assigned=("Week Start", "size"),
                    On_Time=("On Time Flag", "sum")
                )
                .reset_index()
                .sort_values("Week Start")
            )

            weekly["Week Label"] = (
                weekly["Week Start"].dt.strftime("%b %d")
            )

            activity_fig = go.Figure()

            activity_fig.add_trace(
                go.Scatter(
                    x=weekly["Week Label"],
                    y=weekly["Assigned"],
                    name="Tasks assigned",
                    mode="lines+markers",
                    line=dict(
                        color="#06B6D4",
                        width=3,
                        shape="spline"
                    ),
                    marker=dict(size=7),
                    fill="tozeroy",
                    fillcolor="rgba(6,182,212,0.10)",
                    hovertemplate=(
                        "<b>%{x}</b><br>"
                        "Tasks assigned: %{y:,}<extra></extra>"
                    )
                )
            )

            activity_fig.add_trace(
                go.Scatter(
                    x=weekly["Week Label"],
                    y=weekly["On_Time"],
                    name="On-time submissions",
                    mode="lines+markers",
                    line=dict(
                        color="#4F46E5",
                        width=3,
                        shape="spline"
                    ),
                    marker=dict(size=7),
                    fill="tozeroy",
                    fillcolor="rgba(79,70,229,0.07)",
                    hovertemplate=(
                        "<b>%{x}</b><br>"
                        "On-time submissions: %{y:,}<extra></extra>"
                    )
                )
            )

        else:
            activity_fig = go.Figure()
            activity_fig.add_annotation(
                text="No valid task dates available",
                showarrow=False
            )

    else:
        activity_fig = go.Figure()
        activity_fig.add_annotation(
            text="No task activity available",
            showarrow=False
        )

    activity_fig = make_chart_layout(activity_fig)
    activity_fig.update_layout(
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=10)
        ),
        xaxis_title="Week",
        yaxis_title="Number of tasks",
        margin=dict(l=15, r=15, t=45, b=45),
        height=300,
        hovermode="x unified"
    )

    return (
        kpis,
        summary,
        status_fig,
        track_fig,
        activity_fig,
        "●  " + source_label,
        note
    )





# NEXORA_PHASE52C_TASK_INTELLIGENCE_CALLBACK
@app.callback(
    Output("task-intelligence-kpis", "children"),
    Output("task-status-chart", "figure"),
    Output("submission-quality-chart", "figure"),
    Output("track-delivery-chart", "figure"),
    Output("task-intelligence-note", "children"),
    Input("track-filter", "value"),
    Input("status-filter", "value"),
    Input("source-filter", "value")
)
def update_task_intelligence(selected_track, selected_status, source):

    import pandas as pd
    import plotly.graph_objects as go

    interns, tasks = load_workspace_data(source)

    interns = interns.copy()
    tasks = tasks.copy()

    # Apply track filter
    if selected_track and selected_track not in (
        "ALL", "All Tracks", None, ""
    ):
        if "track" in interns.columns:
            interns = interns[
                interns["track"].astype(str).str.strip() == selected_track
            ]

        if "track" in tasks.columns:
            tasks = tasks[
                tasks["track"].astype(str).str.strip() == selected_track
            ]

    # Apply status filter and align task cohort with selected interns
    if selected_status and selected_status not in (
        "ALL", "All Statuses", None, ""
    ):
        if "internship_status" in interns.columns:
            interns = interns[
                interns["internship_status"].astype(str).str.strip()
                == selected_status
            ]

        if "intern_id" in interns.columns and "intern_id" in tasks.columns:
            allowed_ids = set(
                interns["intern_id"].dropna().astype(str).str.strip()
            )
            tasks = tasks[
                tasks["intern_id"].astype(str).str.strip().isin(allowed_ids)
            ]
        else:
            tasks = tasks.iloc[0:0]

    total = len(tasks)

    # Normalize source fields
    if "task_status" in tasks.columns:
        task_status = (
            tasks["task_status"].fillna("Not specified")
            .astype(str).str.strip()
        )
    else:
        task_status = pd.Series(
            ["Not specified"] * total, index=tasks.index
        )

    if "submission_status" in tasks.columns:
        submission_status = (
            tasks["submission_status"].fillna("Pending")
            .astype(str).str.strip()
        )
    else:
        submission_status = pd.Series(
            ["Pending"] * total, index=tasks.index
        )

    completed = int(
        task_status.str.lower().eq("completed").sum()
    )
    in_progress = int(
        task_status.str.lower().eq("in progress").sum()
    )
    not_started = int(
        task_status.str.lower().eq("not started").sum()
    )

    on_time = int(
        submission_status.str.lower().eq("on time").sum()
    )
    late = int(
        submission_status.str.lower().eq("late").sum()
    )
    pending = int(
        submission_status.str.lower().eq("pending").sum()
    )

    completion_rate = completed / total * 100 if total else 0

    submitted = on_time + late
    on_time_rate = on_time / submitted * 100 if submitted else 0

    # KPI cards
    def task_kpi(label, value, subtitle, accent):
        return html.Div(
            [
                html.Div(label, className="phase52c-kpi-label"),
                html.Div(str(value), className="phase52c-kpi-value"),
                html.Div(subtitle, className="phase52c-kpi-subtitle")
            ],
            className=f"phase52c-kpi-card {accent}"
        )

    kpis = [
        task_kpi(
            "TOTAL TASKS",
            f"{total:,}",
            "Tasks in current filtered selection",
            "task-blue"
        ),
        task_kpi(
            "COMPLETED TASKS",
            f"{completed:,}",
            f"{completion_rate:.1f}% of recorded tasks",
            "task-green"
        ),
        task_kpi(
            "ON-TIME SUBMISSIONS",
            f"{on_time:,}",
            f"{on_time_rate:.1f}% of submitted tasks",
            "task-cyan"
        ),
        task_kpi(
            "LATE SUBMISSIONS",
            f"{late:,}",
            "Recorded late submissions",
            "task-amber"
        )
    ]

    # Common chart styling
    def style_chart(fig, height=320):
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#64748B", family="Inter, Arial"),
            margin=dict(l=20, r=20, t=25, b=35),
            height=height,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.18,
                xanchor="center",
                x=0.5
            )
        )
        fig.update_xaxes(
            showgrid=False,
            zeroline=False,
            linecolor="#CBD5E1"
        )
        fig.update_yaxes(
            gridcolor="#E2E8F0",
            zeroline=False,
            linecolor="#CBD5E1"
        )
        return fig

    # A. Task status distribution
    status_labels = ["Completed", "In Progress", "Not Started"]
    status_values = [completed, in_progress, not_started]
    status_colors = ["#10B981", "#2563EB", "#94A3B8"]

    status_fig = go.Figure()

    if sum(status_values):
        status_fig.add_trace(
            go.Pie(
                labels=status_labels,
                values=status_values,
                hole=0.66,
                marker=dict(
                    colors=status_colors,
                    line=dict(color="#FFFFFF", width=3)
                ),
                textinfo="percent",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Tasks: %{value:,}<br>"
                    "Share: %{percent}<extra></extra>"
                )
            )
        )
        status_fig.add_annotation(
            x=0.5,
            y=0.5,
            text=f"<b>{total:,}</b><br><span style='font-size:11px'>TASKS</span>",
            showarrow=False,
            font=dict(size=21, color="#172554")
        )
    else:
        status_fig.add_annotation(
            text="No task records available",
            showarrow=False
        )

    status_fig = style_chart(status_fig)

    # B. Submission quality
    submission_labels = ["On Time", "Late", "Pending"]
    submission_values = [on_time, late, pending]
    submission_colors = ["#10B981", "#F59E0B", "#94A3B8"]

    submission_fig = go.Figure()

    if sum(submission_values):
        submission_fig.add_trace(
            go.Bar(
                x=submission_labels,
                y=submission_values,
                marker=dict(
                    color=submission_colors,
                    line=dict(color="#FFFFFF", width=1)
                ),
                text=submission_values,
                textposition="outside",
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Tasks: %{y:,}<extra></extra>"
                )
            )
        )
        submission_fig.update_yaxes(rangemode="tozero")
    else:
        submission_fig.add_annotation(
            text="No submission records available",
            showarrow=False
        )

    submission_fig = style_chart(submission_fig)

    # C. Track-wise task delivery
    track_fig = go.Figure()

    if total and "track" in tasks.columns:
        track_data = tasks.copy()

        track_data["track"] = (
            track_data["track"].fillna("Unspecified").astype(str)
        )
        track_data["_status"] = task_status

        track_summary = (
            track_data.groupby("track")
            .agg(
                Completed=(
                    "_status",
                    lambda x: x.str.lower().eq("completed").sum()
                ),
                In_Progress=(
                    "_status",
                    lambda x: x.str.lower().eq("in progress").sum()
                ),
                Not_Started=(
                    "_status",
                    lambda x: x.str.lower().eq("not started").sum()
                ),
                Total=("_status", "size")
            )
            .reset_index()
            .sort_values("Total", ascending=False)
            .head(12)
            .sort_values("Total", ascending=True)
        )

        if not track_summary.empty:
            for column, label, color in [
                ("Completed", "Completed", "#10B981"),
                ("In_Progress", "In Progress", "#2563EB"),
                ("Not_Started", "Not Started", "#94A3B8")
            ]:
                track_fig.add_trace(
                    go.Bar(
                        y=track_summary["track"],
                        x=track_summary[column],
                        name=label,
                        orientation="h",
                        marker_color=color,
                        hovertemplate=(
                            "<b>%{y}</b><br>"
                            + label + ": %{x:,}<extra></extra>"
                        )
                    )
                )

            track_fig.update_layout(
                barmode="stack",
                xaxis_title="Number of tasks",
                yaxis_title="",
                height=max(360, len(track_summary) * 42)
            )
        else:
            track_fig.add_annotation(
                text="No track-level task data available",
                showarrow=False
            )
    else:
        track_fig.add_annotation(
            text="No track-level task data available",
            showarrow=False
        )

    track_fig = style_chart(
        track_fig,
        height=max(360, min(600, 12 * 42))
    )
    track_fig.update_layout(
        barmode="stack",
        margin=dict(l=20, r=25, t=25, b=35)
    )

    source_label = (
        "Demo Preview" if source == "DEMO"
        else "Coordinator Workspace"
    )

    note = (
        f"{source_label} · {total:,} tasks analyzed · "
        f"{submitted:,} submitted tasks used for on-time rate. "
        "Pending tasks are excluded from the on-time percentage."
    )

    return kpis, status_fig, submission_fig, track_fig, note




# NEXORA_PHASE52D_RISK_CALLBACK
@app.callback(
    Output("risk-overview-kpis", "children"),
    Output("risk-distribution-chart", "figure"),
    Output("at-risk-interns-table", "data"),
    Output("risk-table-summary", "children"),
    Output("risk-intelligence-note", "children"),
    Input("track-filter", "value"),
    Input("status-filter", "value"),
    Input("source-filter", "value")
)
def update_active_intern_risk(selected_track, selected_status, source):

    import pandas as pd
    import plotly.graph_objects as go

    from datetime import date

    interns, tasks = load_workspace_data(source)

    interns = interns.copy()
    tasks = tasks.copy()

    today = pd.Timestamp(date.today())

    # --------------------------------------------
    # A. Apply existing dashboard filters
    # --------------------------------------------

    if selected_track and selected_track not in (
        "ALL", "All Tracks", None, ""
    ):
        if "track" in interns.columns:
            interns = interns[
                interns["track"].astype(str).str.strip() == selected_track
            ]

    if selected_status and selected_status not in (
        "ALL", "All Statuses", None, ""
    ):
        if "internship_status" in interns.columns:
            interns = interns[
                interns["internship_status"].astype(str).str.strip().str.lower()
                == str(selected_status).strip().lower()
            ]

    # Only currently active interns are assessed.
    if "internship_status" in interns.columns:
        interns = interns[
            interns["internship_status"].astype(str).str.strip().str.lower()
            == "in progress"
        ].copy()
    else:
        interns = interns.iloc[0:0].copy()

    # Align tasks with selected active intern cohort.
    if "intern_id" in interns.columns and "intern_id" in tasks.columns:
        allowed_ids = set(
            interns["intern_id"].dropna().astype(str).str.strip()
        )
        tasks = tasks[
            tasks["intern_id"].astype(str).str.strip().isin(allowed_ids)
        ].copy()
    else:
        tasks = tasks.iloc[0:0].copy()

    # --------------------------------------------
    # B. Initialize intern risk metrics
    # --------------------------------------------

    interns = interns.assign(intern_id=interns["intern_id"].astype(str))

    joining = pd.to_datetime(
        interns.get("joining_date", pd.Series(index=interns.index)),
        errors="coerce"
    )

    ending = pd.to_datetime(
        interns.get("internship_end_date", pd.Series(index=interns.index)),
        errors="coerce"
    )

    duration_weeks = pd.to_numeric(
        interns.get("duration_weeks", pd.Series(index=interns.index)),
        errors="coerce"
    )

    fallback_end = joining + pd.to_timedelta(
        duration_weeks * 7,
        unit="D"
    )

    ending = ending.fillna(fallback_end)

    total_days = (ending - joining).dt.days
    elapsed_days = (today - joining).dt.days

    valid_duration = (
        joining.notna()
        & total_days.gt(0)
    )

    interns["expected_progress"] = 0.0

    interns.loc[valid_duration, "expected_progress"] = (
        elapsed_days[valid_duration]
        / total_days[valid_duration] * 100
    ).clip(0, 100)

    actual_progress = pd.to_numeric(
        interns.get(
            "progress_percentage",
            pd.Series(0, index=interns.index)
        ),
        errors="coerce"
    ).fillna(0).clip(0, 100)

    interns["progress_percentage"] = actual_progress

    interns["progress_gap"] = (
        interns["expected_progress"] - actual_progress
    ).clip(lower=0)

    # --------------------------------------------
    # C. Calculate task-level risk indicators
    # --------------------------------------------

    if not tasks.empty and "task_id" in tasks.columns:

        tasks["due_date"] = pd.to_datetime(
            tasks.get("due_date"),
            errors="coerce"
        )

        task_status = (
            tasks.get(
                "task_status",
                pd.Series("", index=tasks.index)
            )
            .fillna("")
            .astype(str)
            .str.strip()
            .str.lower()
        )

        submission_status = (
            tasks.get(
                "submission_status",
                pd.Series("", index=tasks.index)
            )
            .fillna("")
            .astype(str)
            .str.strip()
            .str.lower()
        )

        tasks["_is_completed"] = task_status.eq("completed")

        tasks["_is_overdue"] = (
            tasks["due_date"].lt(today)
            & ~tasks["_is_completed"]
            & tasks["due_date"].notna()
        )

        tasks["_is_late"] = submission_status.eq("late")

        tasks["_is_submitted"] = submission_status.isin(
            ["late", "on time"]
        )

        task_metrics = tasks.groupby("intern_id").agg(
            total_tasks=("task_id", "count"),
            overdue_tasks=("_is_overdue", "sum"),
            late_tasks=("_is_late", "sum"),
            submitted_tasks=("_is_submitted", "sum")
        )

        interns = interns.join(
            task_metrics,
            on="intern_id"
        )

    else:
        interns["total_tasks"] = 0
        interns["overdue_tasks"] = 0
        interns["late_tasks"] = 0
        interns["submitted_tasks"] = 0

    for col in [
        "total_tasks",
        "overdue_tasks",
        "late_tasks",
        "submitted_tasks"
    ]:
        interns[col] = interns[col].fillna(0).astype(int)

    interns["late_rate"] = (
        interns["late_tasks"]
        / interns["submitted_tasks"].replace(0, pd.NA)
        * 100
    ).fillna(0)

    # --------------------------------------------
    # D. Apply validated refined risk thresholds
    # --------------------------------------------

    enough_submission_data = interns["submitted_tasks"] >= 3

    high_risk = (
        (interns["overdue_tasks"] >= 4)
        | (interns["progress_gap"] >= 35)
        | (
            (interns["overdue_tasks"] >= 3)
            & (interns["progress_gap"] >= 15)
        )
        | (
            enough_submission_data
            & (interns["late_rate"] >= 60)
        )
    )

    medium_risk = (
        (interns["overdue_tasks"] >= 1)
        | (interns["progress_gap"] >= 15)
        | (
            enough_submission_data
            & (interns["late_rate"] >= 30)
        )
    )

    interns["risk_level"] = "Low"

    interns.loc[medium_risk, "risk_level"] = "Medium"
    interns.loc[high_risk, "risk_level"] = "High"

    # No task evidence: do not make an unsupported risk judgment.
    insufficient = interns["total_tasks"] == 0

    interns.loc[
        insufficient,
        "risk_level"
    ] = "Insufficient Data"

    # --------------------------------------------
    # E. Explain classification for each intern
    # --------------------------------------------

    def build_reasons(row):

        if row["risk_level"] == "Insufficient Data":
            return "No task records available for assessment"

        reasons = []

        overdue = int(row["overdue_tasks"])
        gap = float(row["progress_gap"])
        late_rate = float(row["late_rate"])
        submitted = int(row["submitted_tasks"])

        if overdue >= 1:
            reasons.append(f"{overdue} overdue incomplete task(s)")

        if gap >= 15:
            reasons.append(
                f"{gap:.1f} percentage-point progress gap"
            )

        if submitted >= 3 and late_rate >= 30:
            reasons.append(
                f"{late_rate:.1f}% late submission rate"
            )

        if not reasons:
            reasons.append("No major delivery warning indicators")

        return " | ".join(reasons)

    interns["risk_reasons"] = pd.Series(
        [build_reasons(row) for _, row in interns.iterrows()],
        index=interns.index,
        dtype="object"
    )

    # --------------------------------------------
    # F. Risk distribution chart
    # --------------------------------------------

    risk_order = [
        "High",
        "Medium",
        "Low",
        "Insufficient Data"
    ]

    risk_counts = (
        interns["risk_level"]
        .value_counts()
        .reindex(risk_order, fill_value=0)
    )

    risk_colors = [
        "#DC2626",
        "#F59E0B",
        "#10B981",
        "#94A3B8"
    ]

    fig = go.Figure()

    if len(interns):
        fig.add_trace(
            go.Pie(
                labels=risk_order,
                values=risk_counts.tolist(),
                hole=0.66,
                marker=dict(
                    colors=risk_colors,
                    line=dict(color="#FFFFFF", width=3)
                ),
                textinfo="percent",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Interns: %{value}<br>"
                    "Share: %{percent}<extra></extra>"
                )
            )
        )

        fig.add_annotation(
            x=0.5,
            y=0.5,
            text=(
                f"<b>{len(interns)}</b>"
                "<br><span style='font-size:11px'>ACTIVE INTERNS</span>"
            ),
            showarrow=False,
            font=dict(size=21, color="#172554")
        )

    else:
        fig.add_annotation(
            text="No active interns in the selected filters",
            showarrow=False
        )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#64748B", family="Inter, Arial"),
        margin=dict(l=20, r=20, t=30, b=35),
        height=340,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.12,
            xanchor="center",
            x=0.5
        )
    )

    # --------------------------------------------
    # G. Risk KPI cards
    # --------------------------------------------

    high_count = int((interns["risk_level"] == "High").sum())
    medium_count = int((interns["risk_level"] == "Medium").sum())
    low_count = int((interns["risk_level"] == "Low").sum())
    insufficient_count = int(insufficient.sum())

    def risk_kpi(label, value, subtitle, color):
        return html.Div(
            [
                html.Div(label, className="phase52d-kpi-label"),
                html.Div(str(value), className="phase52d-kpi-value"),
                html.Div(subtitle, className="phase52d-kpi-subtitle")
            ],
            className="phase52d-kpi-card",
            style={"borderTop": f"4px solid {color}"}
        )

    kpis = [
        risk_kpi(
            "HIGH RISK",
            high_count,
            "Immediate coordinator attention",
            "#DC2626"
        ),
        risk_kpi(
            "MEDIUM RISK",
            medium_count,
            "Requires closer monitoring",
            "#F59E0B"
        ),
        risk_kpi(
            "ACTIVE INTERNS",
            len(interns),
            "Currently active in selected cohort",
            "#2563EB"
        ),
        risk_kpi(
            "INSUFFICIENT DATA",
            insufficient_count,
            "Awaiting task evidence",
            "#94A3B8"
        )
    ]

    # --------------------------------------------
    # H. Filterable at-risk table
    # --------------------------------------------

    at_risk = interns[
        interns["risk_level"].isin(["High", "Medium"])
    ].copy()

    if "intern_name" not in at_risk.columns:
        at_risk["intern_name"] = "Unnamed"

    if "track" not in at_risk.columns:
        at_risk["track"] = "Unspecified"

    at_risk = at_risk.sort_values(
        ["risk_level", "overdue_tasks", "progress_gap"],
        ascending=[True, False, False]
    )

    table_data = []

    for _, row in at_risk.iterrows():
        table_data.append({
            "intern_id": str(row["intern_id"]),
            "intern_name": str(row["intern_name"]),
            "track": str(row["track"]),
            "risk_level": str(row["risk_level"]),
            "risk_reasons": str(row["risk_reasons"]),
            "progress_percentage": f'{row["progress_percentage"]:.1f}%',
            "expected_progress": f'{row["expected_progress"]:.1f}%',
            "progress_gap": f'{row["progress_gap"]:.1f} pts',
            "overdue_tasks": int(row["overdue_tasks"]),
            "late_rate": f'{row["late_rate"]:.1f}%'
        })

    table_summary = (
        f"{len(at_risk)} at-risk interns · "
        f"{high_count} High · {medium_count} Medium · "
        f"{low_count} Low · {insufficient_count} Insufficient Data"
    )

    if interns.empty:
        table_summary = (
            "No active interns match the selected filters."
        )
        table_data = []

    source_label = (
        "Demo Preview" if source == "DEMO"
        else "Coordinator Workspace"
    )

    note = (
        f"{source_label} · Assessment date: {today.date()} · "
        f"{len(interns)} active interns assessed. "
        "Only active interns are classified. Historical ended interns "
        "are excluded. Pending submissions are not counted as late. "
        "High and Medium classifications are based on recorded "
        "overdue tasks, progress gap and late submission evidence."
    )

    return (
        kpis,
        fig,
        table_data,
        table_summary,
        note
    )




# NEXORA_PHASE53_DECISION_CALLBACK
@app.callback(
    Output("decision-kpis", "children"),
    Output("priority-actions", "children"),
    Output("track-decisions", "children"),
    Output("coordinator-next-steps", "children"),
    Output("decision-intelligence-note", "children"),
    Input("track-filter", "value"),
    Input("status-filter", "value"),
    Input("source-filter", "value")
)
def update_coordinator_decisions(selected_track, selected_status, source):

    import pandas as pd

    from datetime import date

    interns, tasks = load_workspace_data(source)

    interns = interns.copy()
    tasks = tasks.copy()

    today = pd.Timestamp.now(
        tz="Asia/Karachi"
    ).normalize().tz_localize(None)

    # ------------------------------------------------
    # A. Apply dashboard filters
    # ------------------------------------------------

    all_status_values = (
        None, "", "ALL", "All", "All Statuses"
    )

    if (
        selected_track not in all_status_values
        and "track" in interns.columns
    ):
        interns = interns[
            interns["track"].astype(str).str.strip()
            == str(selected_track).strip()
        ]

    # Decision recommendations are only for active interns.
    if (
        selected_status not in all_status_values
        and str(selected_status).strip().lower() != "in progress"
    ):
        interns = interns.iloc[0:0].copy()

    elif "internship_status" in interns.columns:
        interns = interns[
            interns["internship_status"].astype(str).str.strip().str.lower()
            == "in progress"
        ].copy()

    else:
        interns = interns.iloc[0:0].copy()

    if "intern_id" not in interns.columns:
        interns["intern_id"] = pd.Series(dtype=str)

    if "intern_id" not in tasks.columns:
        tasks = tasks.iloc[0:0].copy()

    interns = interns.assign(intern_id=interns["intern_id"].astype(str))

    allowed_ids = set(interns["intern_id"].dropna())

    tasks = tasks.assign(intern_id=tasks["intern_id"].astype(str))

    tasks = tasks[
        tasks["intern_id"].isin(allowed_ids)
    ].copy()

    # ------------------------------------------------
    # B. Safe UI helpers
    # ------------------------------------------------

    def empty_message(message):
        return html.Div(
            message,
            className="phase53-empty"
        )

    def decision_card(title, value, subtitle, accent):
        return html.Div(
            [
                html.Div(title, className="phase53-kpi-label"),
                html.Div(str(value), className="phase53-kpi-value"),
                html.Div(subtitle, className="phase53-kpi-subtitle")
            ],
            className="phase53-kpi-card",
            style={"borderTop": f"4px solid {accent}"}
        )

    def action_card(priority, title, description, recommendation):
        return html.Div(
            [
                html.Div(
                    priority.upper(),
                    className="phase53-priority " + priority.lower()
                ),
                html.Div(title, className="phase53-action-title"),
                html.Div(
                    description,
                    className="phase53-action-description"
                ),
                html.Div(
                    recommendation,
                    className="phase53-action-recommendation"
                )
            ],
            className="phase53-action-card"
        )

    # ------------------------------------------------
    # C. Handle empty or insufficient data
    # ------------------------------------------------

    if interns.empty:

        kpis = [
            decision_card("ACTIVE INTERNS", 0, "Current selection", "#2563EB"),
            decision_card("HIGH PRIORITY", 0, "No active records", "#DC2626"),
            decision_card("TRACKS TO REVIEW", 0, "No matching records", "#F59E0B"),
            decision_card("TASK EVIDENCE", 0, "No matching records", "#06B6D4")
        ]

        note = (
            "Decision Intelligence evaluates active interns only. "
            "Select ALL or In Progress in the Status filter to view "
            "coordinator recommendations."
        )

        return (
            kpis,
            empty_message("No active interns match the selected filters."),
            empty_message("No track-level decisions are available."),
            empty_message("No next steps can be generated for this selection."),
            note
        )

    # ------------------------------------------------
    # D. Calculate intern-level evidence
    # ------------------------------------------------

    joining = pd.to_datetime(
        interns.get(
            "joining_date",
            pd.Series(index=interns.index, dtype=object)
        ),
        errors="coerce"
    )

    ending = pd.to_datetime(
        interns.get(
            "internship_end_date",
            pd.Series(index=interns.index, dtype=object)
        ),
        errors="coerce"
    )

    weeks = pd.to_numeric(
        interns.get(
            "duration_weeks",
            pd.Series(index=interns.index, dtype=float)
        ),
        errors="coerce"
    )

    ending = ending.fillna(
        joining + pd.to_timedelta(weeks * 7, unit="D")
    )

    total_days = (ending - joining).dt.days
    elapsed_days = (today - joining).dt.days

    valid_duration = joining.notna() & total_days.gt(0)

    interns["_expected"] = 0.0

    interns.loc[valid_duration, "_expected"] = (
        elapsed_days[valid_duration]
        / total_days[valid_duration] * 100
    ).clip(0, 100)

    interns["_progress"] = pd.to_numeric(
        interns.get(
            "progress_percentage",
            pd.Series(0, index=interns.index)
        ),
        errors="coerce"
    ).fillna(0).clip(0, 100)

    interns["_gap"] = (
        interns["_expected"] - interns["_progress"]
    ).clip(lower=0)

    # ------------------------------------------------
    # E. Calculate overdue and submission evidence
    # ------------------------------------------------

    if "task_id" not in tasks.columns:
        tasks["task_id"] = range(len(tasks))

    if "task_status" not in tasks.columns:
        tasks["task_status"] = ""

    if "submission_status" not in tasks.columns:
        tasks["submission_status"] = ""

    if "due_date" not in tasks.columns:
        tasks["due_date"] = pd.NaT

    tasks["_status"] = (
        tasks["task_status"].fillna("").astype(str).str.lower().str.strip()
    )

    tasks["_submission"] = (
        tasks["submission_status"]
        .fillna("").astype(str).str.lower().str.strip()
    )

    tasks["_due"] = pd.to_datetime(
        tasks["due_date"],
        errors="coerce"
    )

    tasks["_overdue"] = (
        tasks["_due"].lt(today)
        & tasks["_due"].notna()
        & ~tasks["_status"].eq("completed")
    )

    tasks["_late"] = tasks["_submission"].eq("late")
    tasks["_submitted"] = tasks["_submission"].isin(["late", "on time"])

    if not tasks.empty:
        metrics = tasks.groupby("intern_id").agg(
            total_tasks=("task_id", "count"),
            overdue_tasks=("_overdue", "sum"),
            late_tasks=("_late", "sum"),
            submitted_tasks=("_submitted", "sum")
        )

        interns = interns.join(metrics, on="intern_id")

    else:
        interns["total_tasks"] = 0
        interns["overdue_tasks"] = 0
        interns["late_tasks"] = 0
        interns["submitted_tasks"] = 0

    for col in [
        "total_tasks", "overdue_tasks",
        "late_tasks", "submitted_tasks"
    ]:
        interns[col] = interns[col].fillna(0).astype(int)

    interns["_late_rate"] = (
        interns["late_tasks"]
        / interns["submitted_tasks"].replace(0, pd.NA)
        * 100
    ).fillna(0)

    # ------------------------------------------------
    # F. Generate evidence-based recommendations
    # ------------------------------------------------

    recommendations = []

    for _, row in interns.iterrows():

        total = int(row["total_tasks"])

        # Zero tasks means insufficient evidence.
        if total == 0:
            continue

        overdue = int(row["overdue_tasks"])
        gap = float(row["_gap"])
        late_rate = float(row["_late_rate"])
        submitted = int(row["submitted_tasks"])

        high = (
            overdue >= 4
            or gap >= 35
            or (overdue >= 3 and gap >= 15)
            or (submitted >= 3 and late_rate >= 60)
        )

        medium = (
            overdue >= 1
            or gap >= 15
            or (submitted >= 3 and late_rate >= 30)
        )

        if high:
            priority = "High"

        elif medium:
            priority = "Medium"

        else:
            continue

        evidence = []

        if overdue:
            evidence.append(f"{overdue} overdue incomplete task(s)")

        if gap >= 15:
            evidence.append(f"{gap:.1f}-point progress gap")

        if submitted >= 3 and late_rate >= 30:
            evidence.append(f"{late_rate:.1f}% late submission rate")

        if not evidence:
            continue

        name = str(row.get("intern_name", "Unnamed Intern"))
        intern_id = str(row["intern_id"])
        track = str(row.get("track", "Unspecified"))

        if priority == "High":
            recommendation = (
                "Arrange a priority check-in, identify blockers and "
                "agree on a recovery plan with clear task deadlines."
            )
        else:
            recommendation = (
                "Schedule a follow-up, review pending work and agree "
                "on the next measurable milestone."
            )

        recommendations.append({
            "priority": priority,
            "name": name,
            "intern_id": intern_id,
            "track": track,
            "evidence": " · ".join(evidence),
            "recommendation": recommendation,
            "overdue": overdue,
            "gap": gap
        })

    recommendations.sort(
        key=lambda x: (
            0 if x["priority"] == "High" else 1,
            -x["overdue"],
            -x["gap"]
        )
    )

    high_count = sum(
        x["priority"] == "High" for x in recommendations
    )

    medium_count = sum(
        x["priority"] == "Medium" for x in recommendations
    )

    no_task_count = int((interns["total_tasks"] == 0).sum())

    # ------------------------------------------------
    # G. Track-level delivery analysis
    # ------------------------------------------------

    track_cards = []
    tracks_needing_attention = 0

    if not tasks.empty and "track" in tasks.columns:

        track_data = tasks.copy()

        track_data["track"] = (
            track_data["track"].fillna("Unspecified").astype(str)
        )

        track_summary = track_data.groupby("track").agg(
            total_tasks=("task_id", "count"),
            completed_tasks=(
                "_status",
                lambda x: x.eq("completed").sum()
            ),
            overdue_tasks=("_overdue", "sum"),
            late_tasks=("_late", "sum"),
            submitted_tasks=("_submitted", "sum")
        ).reset_index()

        track_summary["completion_rate"] = (
            track_summary["completed_tasks"]
            / track_summary["total_tasks"].replace(0, 1)
            * 100
        )

        track_summary["late_rate"] = (
            track_summary["late_tasks"]
            / track_summary["submitted_tasks"].replace(0, 1)
            * 100
        )

        track_summary = track_summary.sort_values(
            ["overdue_tasks", "late_rate"],
            ascending=False
        )

        for _, row in track_summary.head(8).iterrows():

            total = int(row["total_tasks"])
            overdue = int(row["overdue_tasks"])
            completion = float(row["completion_rate"])
            late_rate = float(row["late_rate"])
            submitted = int(row["submitted_tasks"])

            # Avoid making strong judgments from tiny samples.
            attention = (
                total >= 5
                and (
                    overdue >= 3
                    or (submitted >= 5 and late_rate >= 40)
                )
            )

            if attention:
                tracks_needing_attention += 1

                status_text = "Coordinator review recommended"
                status_class = "attention"

                reasons = []

                if overdue >= 3:
                    reasons.append(f"{overdue} overdue tasks")

                if submitted >= 5 and late_rate >= 40:
                    reasons.append(f"{late_rate:.1f}% late submissions")

                detail = " · ".join(reasons)

            else:
                status_text = "No major warning from current indicators"
                status_class = "normal"

                detail = (
                    f"{completion:.1f}% task completion · "
                    f"{overdue} overdue tasks"
                )

            track_cards.append(
                html.Div(
                    [
                        html.Div(
                            [
                                html.Div(
                                    str(row["track"]),
                                    className="phase53-track-name"
                                ),
                                html.Span(
                                    status_text,
                                    className=(
                                        "phase53-track-status " + status_class
                                    )
                                )
                            ],
                            className="phase53-track-top"
                        ),
                        html.Div(
                            f"{total:,} tasks · {completion:.1f}% completed",
                            className="phase53-track-metrics"
                        ),
                        html.Div(
                            detail,
                            className="phase53-track-detail"
                        )
                    ],
                    className="phase53-track-card"
                )
            )

    if not track_cards:
        track_cards = [
            empty_message("No track-level task evidence is available.")
        ]

    # ------------------------------------------------
    # H. KPI cards
    # ------------------------------------------------

    kpis = [
        decision_card(
            "ACTIVE INTERNS",
            len(interns),
            "Current filtered cohort",
            "#2563EB"
        ),
        decision_card(
            "HIGH PRIORITY ACTIONS",
            high_count,
            "Require prompt coordinator attention",
            "#DC2626"
        ),
        decision_card(
            "MEDIUM PRIORITY ACTIONS",
            medium_count,
            "Follow-up recommended",
            "#F59E0B"
        ),
        decision_card(
            "TRACKS TO REVIEW",
            tracks_needing_attention,
            "Based on delivery warning indicators",
            "#06B6D4"
        )
    ]

    # ------------------------------------------------
    # I. Priority action cards
    # ------------------------------------------------

    action_cards = []

    for item in recommendations[:12]:

        action_cards.append(
            action_card(
                item["priority"],
                f'{item["name"]} · {item["intern_id"]}',
                (
                    f'Track: {item["track"]} | '
                    f'Evidence: {item["evidence"]}'
                ),
                item["recommendation"]
            )
        )

    if not action_cards:
        action_cards = [
            empty_message(
                "No High or Medium priority actions were identified "
                "from the available records."
            )
        ]

    # ------------------------------------------------
    # J. Coordinator next steps
    # ------------------------------------------------

    next_steps = []

    if high_count:
        next_steps.append(
            f"Contact {high_count} High-priority intern(s) and "
            "review their blockers and overdue tasks."
        )

    if medium_count:
        next_steps.append(
            f"Schedule follow-ups for {medium_count} Medium-priority "
            "intern(s) and agree on measurable milestones."
        )

    if tracks_needing_attention:
        next_steps.append(
            f"Review delivery performance in {tracks_needing_attention} "
            "track(s) showing warning indicators."
        )

    total_overdue = int(interns["overdue_tasks"].sum())

    if total_overdue:
        next_steps.append(
            f"Review the {total_overdue} overdue incomplete task(s) "
            "and confirm revised deadlines where appropriate."
        )

    if no_task_count:
        next_steps.append(
            f"{no_task_count} active intern(s) have no task records. "
            "Assign initial tasks and due dates before assessing delivery."
        )

    if not next_steps:
        next_steps.append(
            "Continue routine monitoring, maintain regular feedback "
            "and review progress at the next coordinator check-in."
        )

    next_step_components = [
        html.Div(
            [
                html.Div(
                    str(index + 1),
                    className="phase53-step-number"
                ),
                html.Div(
                    step,
                    className="phase53-step-text"
                )
            ],
            className="phase53-step"
        )
        for index, step in enumerate(next_steps)
    ]

    note = (
        f"Assessment date: {today.date()} · "
        f"{len(interns)} active interns analyzed. "
        f"{len(tasks):,} task records used. "
        "Recommendations are rule-based and grounded in recorded "
        "task, overdue and progress indicators. They are decision "
        "support suggestions, not automatic actions."
    )

    return (
        kpis,
        action_cards,
        track_cards,
        next_step_components,
        note
    )



# NEXORA_PHASE3_CALLBACK
@app.callback(
    Output("recent-activity-container", "children"),
    Output("track-leaderboard-container", "children"),
    Output("performance-indicators-container", "children"),
    Output("quick-insights-container", "children"),
    Input("track-filter", "value"),
    Input("status-filter", "value"),
    Input("source-filter", "value")
)
def update_phase3_insights(selected_track, selected_status, source):
    import pandas as pd

    interns, tasks = load_workspace_data(source)

    interns = interns.copy()
    tasks = tasks.copy()

    # Apply the same dashboard filters.
    if selected_track and selected_track not in ("ALL", "All Tracks", None, ""):
        if "track" in interns.columns:
            interns = interns[interns["track"] == selected_track]
        if "track" in tasks.columns:
            tasks = tasks[tasks["track"] == selected_track]

    if selected_status and selected_status not in ("ALL", "All Statuses", None, ""):
        if "internship_status" in interns.columns:
            interns = interns[
                interns["internship_status"] == selected_status
            ]

    def empty_state(message):
        return html.Div(message, className="phase3-empty")

    def safe_number(value):
        try:
            return float(pd.to_numeric(value, errors="coerce") or 0)
        except Exception:
            return 0.0

    def insight_card(label, value, description, accent="blue"):
        return html.Div(
            [
                html.Div(label, className="phase3-insight-label"),
                html.Div(str(value), className="phase3-insight-value"),
                html.Div(description, className="phase3-insight-description")
            ],
            className=f"phase3-insight-card accent-{accent}"
        )

    # ------------------------------------------------
    # A. RECENT INTERN RECORDS
    # ------------------------------------------------

    recent_children = []

    if interns.empty:
        recent_children = [
            empty_state(
                "No intern records available in this workspace. "
                "Select Demo Preview to explore sample records."
            )
        ]
    else:
        recent = interns.copy()

        # Prefer real record timestamps when available.
        if "updated_at" in recent.columns and recent["updated_at"].notna().any():
            recent["_sort_date"] = pd.to_datetime(
                recent["updated_at"], errors="coerce"
            )
            recent_label = "Sorted by last updated date"
        elif "created_at" in recent.columns and recent["created_at"].notna().any():
            recent["_sort_date"] = pd.to_datetime(
                recent["created_at"], errors="coerce"
            )
            recent_label = "Sorted by record creation date"
        else:
            recent["_sort_date"] = pd.to_datetime(
                recent.get("joining_date", pd.Series(index=recent.index)),
                errors="coerce"
            )
            recent_label = "Latest joining dates — not record creation dates"

        recent = recent.sort_values(
            "_sort_date", ascending=False, na_position="last"
        ).head(6)

        recent_rows = []

        for _, row in recent.iterrows():
            name = str(row.get("intern_name", "Unknown"))
            intern_id = str(row.get("intern_id", "—"))
            track = str(row.get("track", "—"))
            status = str(row.get("internship_status", "—"))
            joining = str(row.get("joining_date", "—"))
            progress = safe_number(row.get("progress_percentage", 0))

            recent_rows.append(
                html.Tr(
                    [
                        html.Td(
                            [
                                html.Div(name, className="phase3-person-name"),
                                html.Div(intern_id, className="phase3-muted")
                            ]
                        ),
                        html.Td(track),
                        html.Td(joining),
                        html.Td(
                            html.Div(
                                [
                                    html.Div(
                                        f"{progress:.1f}%",
                                        className="phase3-progress-value"
                                    ),
                                    html.Div(
                                        html.Div(
                                            className="phase3-progress-fill",
                                            style={
                                                "width": f"{max(0, min(100, progress))}%"
                                            }
                                        ),
                                        className="phase3-progress-track"
                                    )
                                ],
                                className="phase3-progress-cell"
                            )
                        ),
                        html.Td(
                            html.Span(
                                status,
                                className="phase3-status"
                            )
                        )
                    ]
                )
            )

        recent_children = [
            html.Div(recent_label, className="phase3-data-note"),
            html.Div(
                html.Table(
                    [
                        html.Thead(
                            html.Tr([
                                html.Th("INTERN"),
                                html.Th("TRACK"),
                                html.Th("JOINED"),
                                html.Th("PROGRESS"),
                                html.Th("STATUS")
                            ])
                        ),
                        html.Tbody(recent_rows)
                    ],
                    className="phase3-table"
                ),
                className="phase3-table-scroll"
            )
        ]

    # ------------------------------------------------
    # B. TRACK LEADERBOARD
    # ------------------------------------------------

    leaderboard_children = []

    if interns.empty or "track" not in interns.columns:
        leaderboard_children = [
            empty_state("Track performance data is not available.")
        ]
    else:
        board = interns.copy()

        board["_progress"] = pd.to_numeric(
            board.get("progress_percentage", 0),
            errors="coerce"
        ).fillna(0)

        board["_completed"] = (
            board.get(
                "internship_status",
                pd.Series("", index=board.index)
            )
            .astype(str)
            .str.strip()
            .str.lower()
            .eq("completed")
            .astype(int)
        )

        leaderboard = (
            board.groupby("track", dropna=False)
            .agg(
                interns=("intern_id", "count"),
                avg_progress=("_progress", "mean"),
                completed=("_completed", "sum")
            )
            .reset_index()
        )

        leaderboard["completion_rate"] = (
            leaderboard["completed"] /
            leaderboard["interns"].replace(0, 1) * 100
        )

        leaderboard = leaderboard.sort_values(
            ["completion_rate", "avg_progress", "interns"],
            ascending=[False, False, False]
        ).head(10)

        board_rows = []

        for rank, (_, row) in enumerate(leaderboard.iterrows(), start=1):
            track_name = str(row["track"])
            board_rows.append(
                html.Tr([
                    html.Td(f"#{rank}", className="phase3-rank"),
                    html.Td(track_name),
                    html.Td(str(int(row["interns"]))),
                    html.Td(f'{row["avg_progress"]:.1f}%'),
                    html.Td(f'{row["completion_rate"]:.1f}%')
                ])
            )

        leaderboard_children = [
            html.Div(
                "Ranked by completion rate, then average progress",
                className="phase3-data-note"
            ),
            html.Div(
                html.Table(
                    [
                        html.Thead(
                            html.Tr([
                                html.Th("RANK"),
                                html.Th("TRACK"),
                                html.Th("INTERNS"),
                                html.Th("AVG. PROGRESS"),
                                html.Th("COMPLETION")
                            ])
                        ),
                        html.Tbody(board_rows)
                    ],
                    className="phase3-table"
                ),
                className="phase3-table-scroll"
            )
        ]

    # ------------------------------------------------
    # C. PERFORMANCE INDICATORS
    # ------------------------------------------------

    performance_children = []

    if interns.empty or "performance_category" not in interns.columns:
        performance_children = [
            empty_state("Performance category data is not available.")
        ]
    else:
        categories = [
            ("Excellent", "green"),
            ("Good", "blue"),
            ("Average", "cyan"),
            ("Needs Improvement", "amber")
        ]

        category_values = (
            interns["performance_category"]
            .fillna("Unclassified")
            .astype(str)
            .value_counts()
        )

        total_categories = int(category_values.sum())

        category_cards = []

        for category, accent in categories:
            count = int(category_values.get(category, 0))
            percentage = (
                count / total_categories * 100
                if total_categories else 0
            )

            category_cards.append(
                html.Div(
                    [
                        html.Div(
                            category,
                            className="phase3-category-name"
                        ),
                        html.Div(
                            str(count),
                            className="phase3-category-count"
                        ),
                        html.Div(
                            f"{percentage:.1f}% of classified records",
                            className="phase3-muted"
                        ),
                        html.Div(
                            html.Div(
                                className="phase3-progress-fill",
                                style={"width": f"{percentage}%"}
                            ),
                            className="phase3-progress-track"
                        )
                    ],
                    className=f"phase3-category-card accent-{accent}"
                )
            )

        unclassified = int(category_values.get("Unclassified", 0))

        performance_children = [
            html.Div(
                category_cards,
                className="phase3-category-grid"
            )
        ]

        if unclassified:
            performance_children.append(
                html.Div(
                    f"{unclassified} records have no assigned performance category.",
                    className="phase3-data-note"
                )
            )

    # ------------------------------------------------
    # D. QUICK INSIGHTS
    # ------------------------------------------------

    insight_children = []

    if interns.empty:
        insight_children = [
            empty_state(
                "No records available to generate insights. "
                "Choose Demo Preview or add interns to the workspace."
            )
        ]
    else:
        total = len(interns)

        progress_values = pd.to_numeric(
            interns.get(
                "progress_percentage",
                pd.Series(0, index=interns.index)
            ),
            errors="coerce"
        )

        average_progress = (
            progress_values.mean()
            if progress_values.notna().any()
            else 0
        )

        completed_count = 0
        if "internship_status" in interns.columns:
            completed_count = int(
                interns["internship_status"]
                .astype(str)
                .str.strip()
                .str.lower()
                .eq("completed")
                .sum()
            )

        completion_rate = completed_count / total * 100

        insight_cards = [
            insight_card(
                "TOTAL INTERNS",
                total,
                "Records matching current filters",
                "blue"
            ),
            insight_card(
                "AVERAGE PROGRESS",
                f"{average_progress:.1f}%",
                "Mean recorded progress",
                "cyan"
            ),
            insight_card(
                "COMPLETED INTERNS",
                completed_count,
                f"{completion_rate:.1f}% of filtered interns",
                "green"
            )
        ]

        if "track" in interns.columns:
            track_stats = (
                interns.groupby("track")
                .agg(
                    total=("intern_id", "count"),
                    completed=(
                        "internship_status",
                        lambda x: (
                            x.astype(str).str.strip().str.lower()
                            .eq("completed").sum()
                        )
                    )
                )
            )

            eligible = track_stats[track_stats["total"] >= 3].copy()

            if not eligible.empty:
                eligible["rate"] = (
                    eligible["completed"] /
                    eligible["total"] * 100
                )

                best_track = eligible.sort_values(
                    ["rate", "total"],
                    ascending=[False, False]
                ).iloc[0]

                best_name = str(best_track.name)

                insight_cards.append(
                    insight_card(
                        "LEADING TRACK",
                        best_name,
                        f'{best_track["rate"]:.1f}% completion · '
                        f'{int(best_track["total"])} interns',
                        "amber"
                    )
                )

        if "performance_category" in interns.columns:
            top_category = (
                interns["performance_category"]
                .dropna()
                .astype(str)
                .value_counts()
            )

            if not top_category.empty:
                insight_cards.append(
                    insight_card(
                        "MOST COMMON CATEGORY",
                        top_category.index[0],
                        f"{int(top_category.iloc[0])} interns",
                        "purple"
                    )
                )

        insight_children = [
            html.Div(
                insight_cards,
                className="phase3-insight-grid"
            )
        ]

    return (
        recent_children,
        leaderboard_children,
        performance_children,
        insight_children
    )




# ============================================================
# NEXORA_PHASE55_REPORT_CALLBACKS
# PHASE 5.5 — REPORT GENERATION AND EXPORTS
# ============================================================

def report_safe_number(value, default=0):
    try:
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def report_text(value):
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value)


def build_report_data(source, report_type, intern_id=None):
    interns, tasks = load_workspace_data(source)

    interns = interns.copy()
    tasks = tasks.copy()

    if "intern_id" in interns.columns:
        interns = interns.assign(intern_id=interns["intern_id"].astype(str))

    if "intern_id" in tasks.columns:
        tasks = tasks.assign(intern_id=tasks["intern_id"].astype(str))

    if report_type == "INDIVIDUAL":
        if not intern_id:
            raise ValueError("Please select an intern first.")

        selected = interns[
            interns["intern_id"] == str(intern_id)
        ].copy()

        if selected.empty:
            raise ValueError("The selected intern was not found in this data source.")

        profile = selected.iloc[0].to_dict()

        intern_tasks = tasks[
            tasks["intern_id"] == str(intern_id)
        ].copy()

        total_tasks = len(intern_tasks)

        if "task_status" in intern_tasks.columns:
            completed_tasks = int(
                intern_tasks["task_status"]
                .astype(str).str.strip().str.lower()
                .isin(["completed", "complete"])
                .sum()
            )
        else:
            completed_tasks = 0

        if "submission_status" in intern_tasks.columns:
            submitted_mask = (
                intern_tasks["submission_status"]
                .astype(str).str.strip().str.lower()
                .isin(["submitted", "on time", "late", "approved"])
            )
            submitted_count = int(submitted_mask.sum())

            on_time_count = int(
                intern_tasks["submission_status"]
                .astype(str).str.strip().str.lower()
                .isin(["on time", "ontime"])
                .sum()
            )
        else:
            submitted_count = 0
            on_time_count = 0

        on_time_rate = (
            round(on_time_count / submitted_count * 100, 1)
            if submitted_count else None
        )

        performance = pd.DataFrame([{
            "Total Tasks": total_tasks,
            "Completed Tasks": completed_tasks,
            "Recorded Progress (%)": report_safe_number(
                profile.get("progress_percentage")
            ),
            "Performance Score": report_safe_number(
                profile.get("performance_score")
            ),
            "On-time Submission Rate (%)": (
                on_time_rate if on_time_rate is not None else "Insufficient data"
            ),
            "Task Completion Rate (%)": (
                round(completed_tasks / total_tasks * 100, 1)
                if total_tasks else 0
            )
        }])

        return {
            "source": source,
            "type": report_type,
            "interns": selected,
            "tasks": intern_tasks,
            "profile": profile,
            "performance": performance
        }

    # Cohort report
    total_interns = len(interns)
    total_tasks = len(tasks)

    completed_interns = 0
    if "internship_status" in interns.columns:
        completed_interns = int(
            interns["internship_status"]
            .astype(str).str.strip().str.lower()
            .eq("completed").sum()
        )

    completed_tasks = 0
    if "task_status" in tasks.columns:
        completed_tasks = int(
            tasks["task_status"]
            .astype(str).str.strip().str.lower()
            .isin(["completed", "complete"]).sum()
        )

    task_completion_rate = (
        round(completed_tasks / total_tasks * 100, 1)
        if total_tasks else 0
    )

    if "track" in interns.columns:
        track_summary = (
            interns.groupby("track", dropna=False)
            .agg(
                Total_Interns=("intern_id", "count"),
                Average_Progress=("progress_percentage", "mean"),
                Completed_Interns=(
                    "internship_status",
                    lambda x: x.astype(str).str.strip().str.lower()
                    .eq("completed").sum()
                )
            )
            .reset_index()
        )
        track_summary["Completion_Rate"] = (
            track_summary["Completed_Interns"]
            / track_summary["Total_Interns"].replace(0, 1) * 100
        ).round(1)
    else:
        track_summary = pd.DataFrame()

    if "task_status" in tasks.columns:
        task_status_summary = (
            tasks["task_status"].fillna("Unknown")
            .astype(str).value_counts()
            .rename_axis("Task Status")
            .reset_index(name="Count")
        )
    else:
        task_status_summary = pd.DataFrame()

    if "submission_status" in tasks.columns:
        submission_summary = (
            tasks["submission_status"].fillna("Unknown")
            .astype(str).value_counts()
            .rename_axis("Submission Status")
            .reset_index(name="Count")
        )
    else:
        submission_summary = pd.DataFrame()

    active_count = 0
    if "internship_status" in interns.columns:
        active_count = int(
            interns["internship_status"]
            .astype(str).str.strip().str.lower()
            .eq("in progress").sum()
        )

    # Open tasks whose due date has passed.
    overdue_count = 0
    if {"due_date", "task_status"}.issubset(tasks.columns):
        due = pd.to_datetime(tasks["due_date"], errors="coerce")
        status = tasks["task_status"].astype(str).str.strip().str.lower()
        open_mask = ~status.isin(["completed", "complete", "cancelled"])
        overdue_count = int(
            ((due.dt.date < datetime.now().date()) & open_mask & due.notna()).sum()
        )

    summary = pd.DataFrame([
        {"Metric": "Total Interns", "Value": total_interns},
        {"Metric": "Completed Interns", "Value": completed_interns},
        {"Metric": "Active In Progress Interns", "Value": active_count},
        {"Metric": "Total Tasks", "Value": total_tasks},
        {"Metric": "Completed Tasks", "Value": completed_tasks},
        {"Metric": "Task Completion Rate (%)", "Value": task_completion_rate},
        {"Metric": "Open Tasks Past Due Date", "Value": overdue_count}
    ])

    return {
        "source": source,
        "type": report_type,
        "interns": interns,
        "tasks": tasks,
        "summary": summary,
        "track_summary": track_summary,
        "task_status_summary": task_status_summary,
        "submission_summary": submission_summary
    }


@app.callback(
    Output("report-intern-selector", "options"),
    Output("report-intern-selector", "value"),
    Input("report-source-selector", "value"),
    State("report-intern-selector", "value")
)
def populate_report_interns(source, current_value):
    interns, _ = load_workspace_data(source or "DEMO")

    if interns.empty or "intern_id" not in interns.columns:
        return [], None

    options = []
    for _, row in interns.iterrows():
        intern_id = report_text(row.get("intern_id"))
        name = report_text(row.get("intern_name"))
        track = report_text(row.get("track"))
        label = f"{name} — {intern_id}"
        if track:
            label += f" ({track})"
        options.append({"label": label, "value": intern_id})

    valid_values = {item["value"] for item in options}
    selected = current_value if current_value in valid_values else (
        options[0]["value"] if options else None
    )
    return options, selected


@app.callback(
    Output("report-pdf-download", "data"),
    Input("report-pdf-button", "n_clicks"),
    State("report-source-selector", "value"),
    State("report-type-selector", "value"),
    State("report-intern-selector", "value"),
    prevent_initial_call=True
)
def download_nexora_pdf(clicks, source, report_type, intern_id):
    if not clicks:
        raise PreventUpdate

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak
    )

    data = build_report_data(
        source or "DEMO", report_type or "COHORT", intern_id
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="NexoraBrand",
        parent=styles["Title"],
        textColor=colors.HexColor("#172554"),
        fontSize=22,
        leading=26,
        alignment=TA_CENTER,
        spaceAfter=5
    ))
    styles.add(ParagraphStyle(
        name="NexoraSub",
        parent=styles["Normal"],
        textColor=colors.HexColor("#64748B"),
        fontSize=9,
        alignment=TA_CENTER,
        spaceAfter=16
    ))
    styles.add(ParagraphStyle(
        name="NexoraSection",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#315EFB"),
        fontSize=13,
        spaceBefore=12,
        spaceAfter=7
    ))

    story = [
        Paragraph("NEXORA", styles["NexoraBrand"]),
        Paragraph(
            "INTERNSHIP INTELLIGENCE PLATFORM",
            styles["NexoraSub"]
        ),
        Paragraph(
            "Reporting & Export Intelligence",
            styles["Heading2"]
        ),
        Paragraph(
            f"Data source: {report_text(source)}"
            f" &nbsp;&nbsp; | &nbsp;&nbsp; "
            f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
            styles["Normal"]
        ),
        Spacer(1, 12)
    ]

    def add_pdf_table(rows, widths=None):
        table = Table(rows, colWidths=widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172554")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("LEADING", (0, 0), (-1, -1), 11),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white, colors.HexColor("#F1F5F9")
            ]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
        ]))
        story.append(table)

    if report_type == "INDIVIDUAL":
        profile = data["profile"]
        tasks = data["tasks"]
        performance = data["performance"].iloc[0]

        story.append(Paragraph("Individual Intern Report", styles["NexoraSection"]))

        profile_fields = [
            ("Intern ID", "intern_id"),
            ("Name", "intern_name"),
            ("Track", "track"),
            ("Joining Date", "joining_date"),
            ("Internship Duration", "internship_duration"),
            ("Internship Mode", "internship_mode"),
            ("Internship Status", "internship_status"),
            ("Performance Category", "performance_category")
        ]

        rows = [["Profile Field", "Recorded Information"]]
        for label, key in profile_fields:
            if key in profile:
                rows.append([label, report_text(profile.get(key)) or "Not recorded"])
        add_pdf_table(rows, [2.1 * inch, 4.8 * inch])

        story.append(Paragraph("Performance Summary", styles["NexoraSection"]))
        metric_rows = [["Metric", "Recorded Value"]]
        for key, value in performance.items():
            metric_rows.append([str(key), str(value)])
        add_pdf_table(metric_rows, [3.5 * inch, 3.4 * inch])

        story.append(Paragraph("Task History", styles["NexoraSection"]))

        task_columns = [
            ("task_name", "Task"),
            ("week_number", "Week"),
            ("due_date", "Due Date"),
            ("task_status", "Task Status"),
            ("submission_status", "Submission")
        ]
        available = [(key, label) for key, label in task_columns if key in tasks.columns]
        task_rows = [[label for _, label in available]]

        for _, task in tasks.head(35).iterrows():
            task_rows.append([
                report_text(task.get(key))[:90] for key, _ in available
            ])

        if not available:
            task_rows = [["No task history recorded"]]
        elif len(task_rows) == 1:
            task_rows.append(["No task records"] + [""] * (len(available) - 1))

        add_pdf_table(task_rows)

        if len(tasks) > 35:
            story.append(Spacer(1, 6))
            story.append(Paragraph(
                f"Showing 35 of {len(tasks)} task records. "
                "The Excel workbook contains the full task history.",
                styles["Normal"]
            ))

    else:
        story.append(Paragraph("Cohort Performance Overview", styles["NexoraSection"]))

        summary_rows = [["Metric", "Value"]]
        for _, row in data["summary"].iterrows():
            summary_rows.append([
                report_text(row["Metric"]),
                report_text(row["Value"])
            ])
        add_pdf_table(summary_rows, [4.7 * inch, 2.2 * inch])

        story.append(Paragraph("Track-wise Performance", styles["NexoraSection"]))
        track = data["track_summary"]

        if not track.empty:
            track_rows = [[
                "Track", "Interns", "Completed", "Avg Progress", "Completion %"
            ]]
            for _, row in track.iterrows():
                track_rows.append([
                    report_text(row.get("track")),
                    report_text(row.get("Total_Interns")),
                    report_text(row.get("Completed_Interns")),
                    (
                        f'{report_safe_number(row.get("Average_Progress")):.1f}%'
                    ),
                    f'{report_safe_number(row.get("Completion_Rate")):.1f}%'
                ])
            add_pdf_table(
                track_rows,
                [2.2 * inch, 0.8 * inch, 0.9 * inch, 1.4 * inch, 1.3 * inch]
            )
        else:
            story.append(Paragraph("No track summary available.", styles["Normal"]))

        story.append(Paragraph("Task Status Distribution", styles["NexoraSection"]))
        status = data["task_status_summary"]
        if not status.empty:
            rows = [["Task Status", "Count"]]
            rows += [
                [report_text(r.iloc[0]), report_text(r.iloc[1])]
                for _, r in status.iterrows()
            ]
            add_pdf_table(rows, [4.7 * inch, 2.2 * inch])

        story.append(Paragraph("Submission Status Distribution", styles["NexoraSection"]))
        submissions = data["submission_summary"]
        if not submissions.empty:
            rows = [["Submission Status", "Count"]]
            rows += [
                [report_text(r.iloc[0]), report_text(r.iloc[1])]
                for _, r in submissions.iterrows()
            ]
            add_pdf_table(rows, [4.7 * inch, 2.2 * inch])

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(
            0.55 * inch, 0.32 * inch,
            "NEXORA | Internship Intelligence Platform"
        )
        canvas.drawRightString(
            7.95 * inch, 0.32 * inch,
            f"Page {document.page}"
        )
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    buffer.seek(0)

    prefix = "individual" if report_type == "INDIVIDUAL" else "cohort"
    filename = (
        f"NEXORA_{prefix}_report_"
        f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    )
    return dcc.send_bytes(buffer.getvalue(), filename)


@app.callback(
    Output("report-excel-download", "data"),
    Input("report-excel-button", "n_clicks"),
    State("report-source-selector", "value"),
    State("report-type-selector", "value"),
    State("report-intern-selector", "value"),
    prevent_initial_call=True
)
def download_nexora_excel(clicks, source, report_type, intern_id):
    if not clicks:
        raise PreventUpdate

    data = build_report_data(
        source or "DEMO", report_type or "COHORT", intern_id
    )

    buffer = io.BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        if report_type == "INDIVIDUAL":
            profile = data["profile"]

            pd.DataFrame([
                {"Field": key, "Recorded Value": report_text(value)}
                for key, value in profile.items()
            ]).to_excel(writer, sheet_name="Intern Profile", index=False)

            data["performance"].to_excel(
                writer, sheet_name="Performance Summary", index=False
            )

            data["tasks"].to_excel(
                writer, sheet_name="Task History", index=False
            )

        else:
            data["summary"].to_excel(
                writer, sheet_name="Cohort Summary", index=False
            )
            data["interns"].to_excel(
                writer, sheet_name="Intern Records", index=False
            )
            data["tasks"].to_excel(
                writer, sheet_name="Task Records", index=False
            )
            data["track_summary"].to_excel(
                writer, sheet_name="Track Analysis", index=False
            )
            data["task_status_summary"].to_excel(
                writer, sheet_name="Task Status", index=False
            )
            data["submission_summary"].to_excel(
                writer, sheet_name="Submission Analysis", index=False
            )

        # Improve workbook readability.
        workbook = writer.book
        for sheet in workbook.worksheets:
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions

            for column_cells in sheet.columns:
                values = [
                    len(str(cell.value))
                    for cell in column_cells
                    if cell.value is not None
                ]
                width = min(max(max(values, default=10) + 2, 12), 38)
                sheet.column_dimensions[
                    column_cells[0].column_letter
                ].width = width

            for cell in sheet[1]:
                cell.font = cell.font.copy(
                    bold=True, color="FFFFFF"
                )
                from openpyxl.styles import PatternFill
                cell.fill = PatternFill(
                    fill_type="solid", fgColor="172554"
                )

    buffer.seek(0)

    prefix = "individual" if report_type == "INDIVIDUAL" else "cohort"
    filename = (
        f"NEXORA_{prefix}_report_"
        f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    )

    return dcc.send_bytes(buffer.getvalue(), filename)






# ============================================================
# NEXORA_PHASE55_INTERN_SELECTOR_TOGGLE
# Enable intern selection only for Individual reports.
# ============================================================

@app.callback(
    Output("report-intern-selector", "disabled"),
    Output("report-intern-selector", "style"),
    Input("report-type-selector", "value")
)
def toggle_report_intern_selector(report_type):
    individual_mode = report_type == "INDIVIDUAL"

    return (
        not individual_mode,
        {"opacity": "1"} if individual_mode
        else {"opacity": "0.55"}
    )



# ============================================================
# NEXORA_PHASE56_CERTIFICATE_CALLBACKS
# PHASE 5.6 — ELIGIBILITY, GENERATION, ISSUANCE & HISTORY
# ============================================================

def ensure_certificate_table():
    """Create only the new certificate table; never alter existing tables."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS certificates (
                certificate_id INTEGER PRIMARY KEY AUTOINCREMENT,
                certificate_no TEXT NOT NULL UNIQUE,
                source TEXT NOT NULL,
                intern_id TEXT NOT NULL,
                intern_name TEXT NOT NULL,
                organization TEXT NOT NULL,
                signatory TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'GENERATED',
                generated_at TEXT NOT NULL,
                issued_at TEXT
            )
        """)
        conn.commit()


def get_certificate_eligible(source):
    source = source or "DEMO"
    if source not in ("DEMO", "WORKSPACE"):
        return pd.DataFrame(
            columns=["intern_id", "intern_name", "track", "progress", "tasks"]
        )

    interns, tasks = load_workspace_data(source)

    if interns.empty or tasks.empty:
        return pd.DataFrame(
            columns=["intern_id", "intern_name", "track", "progress", "tasks"]
        )

    required_intern_cols = {
        "intern_id", "intern_name", "internship_status",
        "progress_percentage", "assigned_tasks", "track"
    }
    required_task_cols = {"intern_id", "task_status"}

    if not required_intern_cols.issubset(interns.columns):
        return pd.DataFrame(
            columns=["intern_id", "intern_name", "track", "progress", "tasks"]
        )

    if not required_task_cols.issubset(tasks.columns):
        return pd.DataFrame(
            columns=["intern_id", "intern_name", "track", "progress", "tasks"]
        )

    eligible_rows = []

    for _, intern in interns.iterrows():
        intern_id = str(intern.get("intern_id", "")).strip()
        status = str(intern.get("internship_status", "")).strip().lower()

        try:
            progress = float(intern.get("progress_percentage", 0) or 0)
            assigned = int(float(intern.get("assigned_tasks", 0) or 0))
        except (TypeError, ValueError):
            continue

        if status != "completed" or progress < 100 or assigned <= 0:
            continue

        intern_tasks = tasks[
            tasks["intern_id"].astype(str).str.strip() == intern_id
        ]

        if len(intern_tasks) != assigned:
            continue

        task_status = (
            intern_tasks["task_status"]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.lower()
        )

        completed_count = int(task_status.isin(["completed", "complete"]).sum())

        if completed_count != assigned:
            continue

        eligible_rows.append({
            "intern_id": intern_id,
            "intern_name": str(intern.get("intern_name", "")),
            "track": str(intern.get("track", "")),
            "progress": f"{progress:.0f}%",
            "tasks": f"{completed_count}/{assigned}"
        })

    if not eligible_rows:
        return pd.DataFrame(
            columns=["intern_id", "intern_name", "track", "progress", "tasks"]
        )

    return pd.DataFrame(eligible_rows)


@app.callback(
    Output("certificate-intern-selector", "options"),
    Output("certificate-intern-selector", "value"),
    Output("certificate-eligibility-table", "data"),
    Output("certificate-eligibility-note", "children"),
    Input("certificate-source-selector", "value"),
    State("certificate-intern-selector", "value")
)
def populate_certificate_eligible(source, current_value):
    source = source or "DEMO"
    if source not in ("DEMO", "WORKSPACE"):
        return [], None, [], "Invalid certificate data source."
    eligible = get_certificate_eligible(source)

    records = eligible.to_dict("records")
    options = [
        {
            "label": f'{r["intern_name"]} — {r["intern_id"]}',
            "value": r["intern_id"]
        }
        for r in records
    ]

    valid_ids = {item["value"] for item in options}
    selected = (
        current_value if current_value in valid_ids
        else (options[0]["value"] if options else None)
    )

    if source == "DEMO":
        note = (
            f"Demo Preview: {len(records)} eligible intern(s). "
            "PDFs generated here are marked PREVIEW and are not "
            "saved to certificate history."
        )
    else:
        note = (
            f"Coordinator Workspace: {len(records)} eligible intern(s). "
            "Generated and issued certificates will be recorded "
            "in the workspace certificate history."
        )

    if not records:
        note += " No interns currently meet all completion requirements."

    return options, selected, records, note


@app.callback(
    Output("certificate-pdf-download", "data"),
    Output("certificate-action-note", "children"),
    Input("certificate-generate-button", "n_clicks"),
    State("certificate-source-selector", "value"),
    State("certificate-intern-selector", "value"),
    State("certificate-organization", "value"),
    State("certificate-signatory", "value"),
    prevent_initial_call=True
)

def generate_internship_certificate(
    clicks, source, intern_id, organization, signatory
):
    if not clicks:
        return no_update, no_update

    source = source or "DEMO"
    if source not in ("DEMO", "WORKSPACE"):
        return no_update, "Invalid certificate data source. Please refresh the page."

    organization = str(organization or "").strip()
    signatory = str(signatory or "").strip()

    if not intern_id:
        return no_update, "Please select an eligible intern."

    if not organization or not signatory:
        return no_update, (
            "Please enter both the issuing organization and "
            "authorized signatory before generating the certificate."
        )

    eligible = get_certificate_eligible(source)

    if eligible.empty or "intern_id" not in eligible.columns:
        return no_update, (
            "No eligible interns are currently available for this "
            "certificate source."
        )

    selected = eligible[
        eligible["intern_id"].astype(str) == str(intern_id)
    ]

    if selected.empty:
        return no_update, (
            "Certificate generation blocked: this intern does not "
            "currently meet all eligibility requirements."
        )

    interns, _ = load_workspace_data(source)
    profile_rows = interns[
        interns["intern_id"].astype(str).str.strip() == str(intern_id)
    ]

    if profile_rows.empty:
        return no_update, "Intern profile could not be found."

    profile = profile_rows.iloc[0]

    intern_name = str(profile.get("intern_name", "Intern") or "Intern").strip()
    track = str(profile.get("track", "") or "Internship Program").strip()
    start_date_raw = str(profile.get("joining_date", "") or "").strip()
    end_date_raw = str(profile.get("internship_end_date", "") or "").strip()
    intern_code = str(intern_id).strip()

    from datetime import datetime as _dt
    from uuid import uuid4
    from math import sin, cos, pi

    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib import colors as cert_colors
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.lib.utils import simpleSplit
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics import renderPDF

    now = _dt.now()
    generated_at = now.strftime("%Y-%m-%d %H:%M:%S")
    issue_date = now.strftime("%d %B %Y")
    is_preview = source == "DEMO"

    if is_preview:
        certificate_no = (
            "PREVIEW-" + now.strftime("%Y%m%d%H%M%S")
            + "-" + uuid4().hex[:5].upper()
        )
    else:
        certificate_no = (
            "NXR-" + now.strftime("%Y%m%d") + "-"
            + uuid4().hex[:7].upper()
        )

    def display_date(value):
        if not value or value.lower() in ("nan", "none", "nat"):
            return "Not specified"
        try:
            parsed = _dt.fromisoformat(value[:10])
            return parsed.strftime("%d %B %Y")
        except Exception:
            return value[:25]

    start_date = display_date(start_date_raw)
    end_date = display_date(end_date_raw)

    try:
        weeks = int(float(profile.get("duration_weeks", 4) or 4))
        if weeks <= 0 or weeks > 52:
            weeks = 4
    except (TypeError, ValueError):
        weeks = 4

    buffer = io.BytesIO()
    page_width, page_height = landscape(letter)
    pdf = canvas.Canvas(buffer, pagesize=(page_width, page_height))
    pdf.setTitle(f"Certificate of Completion - {intern_name}")
    pdf.setAuthor("Internlytic Technologies")

    # Palette
    teal = cert_colors.HexColor("#079BA5")
    cyan = cert_colors.HexColor("#19C6D2")
    charcoal = cert_colors.HexColor("#263746")
    dark = cert_colors.HexColor("#1D2935")
    muted = cert_colors.HexColor("#64748B")
    pale = cert_colors.HexColor("#E9F4F4")
    watermark = cert_colors.HexColor("#F0F4F4")
    gold = cert_colors.HexColor("#C89B36")
    gold_light = cert_colors.HexColor("#E8CF83")
    white = cert_colors.white

    # Helpers
    def polygon(points, fill):
        path = pdf.beginPath()
        path.moveTo(points[0][0], points[0][1])
        for px, py in points[1:]:
            path.lineTo(px, py)
        path.close()
        pdf.setFillColor(fill)
        pdf.drawPath(path, fill=1, stroke=0)

    def centered_wrapped(text, cx, y, font, size, max_width,
                         leading=None, color=dark):
        leading = leading or size * 1.35
        lines = simpleSplit(str(text), font, size, max_width)
        pdf.setFillColor(color)
        pdf.setFont(font, size)
        for line in lines:
            pdf.drawCentredString(cx, y, line)
            y -= leading
        return y

    def fitted_center(text, cx, y, font, preferred, min_size, max_width,
                      color=dark):
        size = preferred
        while size > min_size and stringWidth(
            str(text), font, size
        ) > max_width:
            size -= 0.5
        pdf.setFillColor(color)
        pdf.setFont(font, size)
        pdf.drawCentredString(cx, y, str(text))
        return size

    # Clean white background.
    pdf.setFillColor(white)
    pdf.rect(0, 0, page_width, page_height, fill=1, stroke=0)

    # Soft central geometric watermark.
    pdf.saveState()
    pdf.setFillColor(watermark)
    pdf.setFont("Helvetica-Bold", 49)
    pdf.drawCentredString(425, 286, "INTERNLYTIC")
    pdf.setFillColor(cert_colors.HexColor("#F3F6F6"))
    pdf.setFont("Helvetica", 19)
    pdf.drawCentredString(425, 260, "T E C H N O L O G I E S")

    triangle = pdf.beginPath()
    triangle.moveTo(285, 320)
    triangle.lineTo(425, 475)
    triangle.lineTo(565, 320)
    triangle.close()
    pdf.setStrokeColor(cert_colors.HexColor("#F2F6F6"))
    pdf.setLineWidth(13)
    pdf.drawPath(triangle, fill=0, stroke=1)
    pdf.restoreState()

    # Top-right geometric accents.
    polygon(
        [(680, page_height), (page_width, page_height),
         (page_width, 492), (748, 536)],
        charcoal
    )
    polygon(
        [(748, 536), (page_width, 492),
         (page_width, 445), (720, 493)],
        teal
    )
    polygon(
        [(page_width, 612), (page_width, 560), (764, 612)],
        cyan
    )

    # Bottom-left geometric accents.
    polygon([(0, 0), (0, 112), (112, 0)], teal)
    polygon([(0, 0), (74, 0), (0, 74)], charcoal)
    polygon([(0, 112), (45, 67), (0, 35)], cyan)

    # Top-left brand emblem: clean geometric ribbon mark.
    polygon([(43, 566), (60, 590), (77, 566)], teal)
    polygon([(43, 566), (60, 542), (60, 566)], charcoal)
    polygon([(60, 566), (77, 566), (60, 542)], cyan)

    pdf.setFillColor(charcoal)
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(84, 568, "INTERNLYTIC")
    pdf.setFillColor(teal)
    pdf.setFont("Helvetica", 7.5)
    pdf.drawString(85, 555, "T E C H N O L O G I E S")

    # Verification panel and QR.
    pdf.setFillColor(dark)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(42, 490, "Verify")
    pdf.drawString(42, 476, "Certificate")

    qr_payload = "\n".join([
        "INTERNLYTIC TECHNOLOGIES",
        f"Certificate: {certificate_no}",
        f"Intern ID: {intern_code}",
        f"Intern Name: {intern_name}",
        f"Track: {track}",
        f"Issue Date: {issue_date}",
        f"Source: {source}"
    ])

    qr = QrCodeWidget(qr_payload)
    x0, y0, x1, y1 = qr.getBounds()
    qr_size = 73
    drawing = Drawing(
        qr_size,
        qr_size,
        transform=[
            qr_size / (x1 - x0), 0,
            0, qr_size / (y1 - y0),
            -x0 * qr_size / (x1 - x0),
            -y0 * qr_size / (y1 - y0)
        ]
    )
    drawing.add(qr)
    renderPDF.draw(drawing, pdf, 39, 390)

    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 6.5)
    pdf.drawString(41, 381, "Scan for certificate details")

    # Main title and recipient block.
    center_x = 455
    main_width = 570

    pdf.setFillColor(charcoal)
    pdf.setFont("Times-Bold", 37)
    pdf.drawCentredString(center_x, 520, "CERTIFICATE")

    pdf.setFillColor(teal)
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawCentredString(center_x, 495, "OF COMPLETION")

    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 10)
    pdf.drawCentredString(center_x, 468, "IS PRESENTED TO :")

    fitted_center(
        intern_name, center_x, 435, "Helvetica", 25, 15,
        main_width, charcoal
    )

    pdf.setStrokeColor(charcoal)
    pdf.setLineWidth(0.8)
    pdf.line(195, 420, 715, 420)

    # Completion statement.
    centered_wrapped(
        f"For successfully completing the {weeks}-weeks - remote internship program in",
        center_x, 392, "Helvetica", 10, main_width, 14, dark
    )

    fitted_center(
        track, center_x, 367, "Helvetica-Bold", 15, 10,
        main_width, charcoal
    )

    centered_wrapped(
        f"at {organization}.",
        center_x, 345, "Helvetica", 10, main_width, 13, dark
    )

    centered_wrapped(
        "During the program, the participant completed practical assignments, "
        "learning activities, and project requirements relevant to their selected track.",
        center_x, 321, "Helvetica", 9, main_width, 13, muted
    )

    # Four-column metadata row.
    columns = [205, 355, 505, 655]
    metadata = [
        ("START DATE", start_date),
        ("END DATE", end_date),
        ("INTERN ID", intern_code),
        ("ISSUE DATE", issue_date)
    ]

    pdf.setStrokeColor(cert_colors.HexColor("#D8E2E5"))
    pdf.setLineWidth(0.7)
    pdf.line(155, 237, 750, 237)

    for index, (label, value) in enumerate(metadata):
        cx = columns[index]
        pdf.setFillColor(teal)
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawCentredString(cx, 218, label)

        fitted_center(
            value, cx, 199, "Helvetica-Bold", 9, 7, 138, charcoal
        )

        if index < 3:
            pdf.setStrokeColor(cert_colors.HexColor("#E2E8F0"))
            pdf.line(cx + 75, 190, cx + 75, 229)

    # Gold scalloped completion seal.
    seal_x, seal_y = 455, 91
    points = []
    for i in range(64):
        angle = (2 * pi * i / 64) - pi / 2
        radius = 29 if i % 2 == 0 else 25
        points.append((
            seal_x + radius * cos(angle),
            seal_y + radius * sin(angle)
        ))

    polygon(points, gold)
    pdf.setFillColor(gold_light)
    pdf.circle(seal_x, seal_y, 21, fill=1, stroke=0)
    pdf.setStrokeColor(gold)
    pdf.setLineWidth(1)
    pdf.circle(seal_x, seal_y, 17, fill=0, stroke=1)

    pdf.setFillColor(charcoal)
    pdf.setFont("Helvetica-Bold", 6.5)
    pdf.drawCentredString(seal_x, seal_y + 4, "CERTIFICATE")
    pdf.drawCentredString(seal_x, seal_y - 5, "OF COMPLETION")

    # Two hanging gold ribbons.
    polygon(
        [(seal_x - 18, 69), (seal_x - 5, 69),
         (seal_x - 8, 37), (seal_x - 15, 44)],
        gold
    )
    polygon(
        [(seal_x + 5, 69), (seal_x + 18, 69),
         (seal_x + 15, 44), (seal_x + 8, 37)],
        gold_light
    )

    # Small circular organization stamp.
    stamp_x, stamp_y = 585, 84
    pdf.setStrokeColor(teal)
    pdf.setLineWidth(1.1)
    pdf.circle(stamp_x, stamp_y, 19, fill=0, stroke=1)
    pdf.circle(stamp_x, stamp_y, 15, fill=0, stroke=1)
    pdf.setFillColor(teal)
    pdf.setFont("Helvetica-Bold", 4.8)
    pdf.drawCentredString(stamp_x, stamp_y + 3, "INTERNLYTIC")
    pdf.setFont("Helvetica", 4.5)
    pdf.drawCentredString(stamp_x, stamp_y - 4, "TECHNOLOGIES")

    # Authorized signatory: preserve the existing user-entered name.
    sign_x = 695
    pdf.setStrokeColor(charcoal)
    pdf.setLineWidth(0.8)
    pdf.line(625, 82, 765, 82)

    sign_lines = simpleSplit(
        signatory, "Helvetica-Bold", 9, 145
    )
    pdf.setFillColor(charcoal)
    pdf.setFont("Helvetica-Bold", 9)
    for i, line in enumerate(sign_lines[:2]):
        pdf.drawCentredString(sign_x, 68 - (i * 11), line)

    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 7)
    pdf.drawCentredString(sign_x, 43, "Authorized Signatory")
    pdf.setFont("Helvetica", 6.5)
    pdf.drawCentredString(sign_x, 32, organization[:55])

    # Certificate number in the footer.
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 6.5)
    pdf.drawString(120, 22, f"Certificate No: {certificate_no}")

    # Demo watermark: always visible on demo certificates.
    if is_preview:
        pdf.saveState()
        pdf.setFillColor(
            cert_colors.Color(0.78, 0.12, 0.12, alpha=0.12)
        )
        pdf.setFont("Helvetica-Bold", 48)
        pdf.translate(page_width / 2, page_height / 2)
        pdf.rotate(28)
        pdf.drawCentredString(0, 0, "DEMO PREVIEW")
        pdf.restoreState()

    pdf.save()
    pdf_bytes = buffer.getvalue()

    # Preserve existing workspace history behavior.
    if not is_preview:
        try:
            ensure_certificate_table()
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute("""
                    INSERT INTO certificates (
                        certificate_no, source, intern_id, intern_name,
                        organization, signatory, status, generated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'GENERATED', ?)
                """, (
                    certificate_no, "WORKSPACE", str(intern_id),
                    intern_name, organization, signatory, generated_at
                ))
                conn.commit()
        except Exception:
            return no_update, (
                "Certificate PDF could not be finalized because its "
                "history record could not be saved. Please retry or "
                "contact the administrator."
            )

    filename = (
        "NEXORA_PREVIEW_CERTIFICATE_" if is_preview
        else "NEXORA_CERTIFICATE_"
    ) + f"{str(intern_id).replace('/', '-')}.pdf"

    note = (
        f"Preview certificate generated: {certificate_no}. "
        "No permanent record was saved."
        if is_preview else
        f"Certificate generated and saved. Number: {certificate_no}. "
        "Current status: GENERATED. Use Mark as Issued after authorization."
    )

    return dcc.send_bytes(pdf_bytes, filename), note

@app.callback(
    Output("certificate-action-note", "children", allow_duplicate=True),
    Input("certificate-issue-button", "n_clicks"),
    State("certificate-source-selector", "value"),
    State("certificate-intern-selector", "value"),
    prevent_initial_call=True
)
def mark_certificate_as_issued(clicks, source, intern_id):
    if not clicks:
        return no_update

    source = source or "DEMO"
    if source not in ("DEMO", "WORKSPACE"):
        return "Invalid certificate data source. Please refresh the page."

    if source == "DEMO":
        return (
            "Demo Preview is read-only. Permanent issuance tracking is "
            "available only in Coordinator Workspace."
        )

    if not intern_id:
        return "Please select an eligible intern."

    try:
        with sqlite3.connect(DB_PATH) as conn:
            table = conn.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table' AND name='certificates'
            """).fetchone()

            if not table:
                return "No generated certificate record exists yet."

            record = conn.execute("""
                SELECT certificate_no, status
                FROM certificates
                WHERE source='WORKSPACE' AND intern_id=?
                ORDER BY generated_at DESC
                LIMIT 1
            """, (str(intern_id),)).fetchone()

            if not record:
                return "Generate a certificate before marking it as issued."

            certificate_no, current_status = record

            if current_status == "ISSUED":
                return f"{certificate_no} is already marked as ISSUED."

            conn.execute("""
                UPDATE certificates
                SET status='ISSUED', issued_at=?
                WHERE certificate_no=?
            """, (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                certificate_no
            ))
            conn.commit()

        return (
            f"Certificate {certificate_no} successfully marked as ISSUED."
        )

    except Exception:
        return (
            "Could not update certificate status due to a database error. "
            "Please retry or contact the administrator."
        )


@app.callback(
    Output("certificate-history-table", "data"),
    Input("certificate-source-selector", "value"),
    Input("certificate-generate-button", "n_clicks"),
    Input("certificate-issue-button", "n_clicks")
)
def refresh_certificate_history(source, generate_clicks, issue_clicks):
    source = source or "DEMO"
    if source not in ("DEMO", "WORKSPACE"):
        return []
    if source != "WORKSPACE":
        return []

    try:
        with sqlite3.connect(DB_PATH) as conn:
            exists = conn.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table' AND name='certificates'
            """).fetchone()

            if not exists:
                return []

            history = pd.read_sql_query("""
                SELECT
                    certificate_no,
                    intern_id,
                    organization,
                    status,
                    generated_at,
                    issued_at
                FROM certificates
                WHERE source='WORKSPACE'
                ORDER BY generated_at DESC
                LIMIT 500
            """, conn)

        return history.fillna("").to_dict("records")

    except Exception:
        return []







# ============================================================
# PHASE 5.9 — WORKSPACE TASK MANAGEMENT CALLBACKS
# ============================================================

@app.callback(
    Output("task-intern-selector", "options"),
    Output("task-workspace-note", "children"),
    Input("nexora-main-tabs", "value"),
    Input("task-action-message", "children")
)
def populate_task_interns(active_tab, action_message):
    try:
        interns = intern_backend.get_interns()

        if interns.empty:
            return [], (
                "No Workspace interns found. Add an intern in Intern Explorer "
                "before assigning tasks. Demo Preview records are read-only."
            )

        options = [
            {
                "label": f"{row['intern_name']} ({row['intern_id']})",
                "value": row["intern_id"]
            }
            for _, row in interns.iterrows()
        ]

        return options, (
            f"{len(options)} Workspace intern(s) available. "
            "Tasks created here are saved to the Coordinator Workspace."
        )

    except Exception:
        return [], (
            "Workspace intern records could not be loaded. "
            "Please check the database and retry."
        )


@app.callback(
    Output("task-kpi-total", "children"),
    Output("task-kpi-completed", "children"),
    Output("task-kpi-progress", "children"),
    Output("task-kpi-overdue", "children"),
    Input("nexora-main-tabs", "value"),
    Input("task-action-message", "children"),
    Input("task-status-filter", "value")
)
def update_task_management_kpis(active_tab, action_message, status_filter):
    try:
        tasks = task_backend.list_tasks() or []

        if not tasks:
            return "0", "0", "0", "0"

        total = len(tasks)

        completed = sum(
            1 for row in tasks
            if str(row.get("task_status") or "").strip().lower()
            == "completed"
        )

        in_progress = sum(
            1 for row in tasks
            if str(row.get("task_status") or "").strip().lower()
            == "in progress"
        )

        today = pd.Timestamp.today().normalize()
        overdue = 0

        for row in tasks:
            status = str(row.get("task_status") or "").strip().lower()
            due_date = pd.to_datetime(
                row.get("due_date"), errors="coerce"
            )

            if (
                not pd.isna(due_date)
                and due_date.normalize() < today
                and status != "completed"
            ):
                overdue += 1

        return (
            str(total),
            str(completed),
            str(in_progress),
            str(overdue)
        )

    except Exception:
        return "—", "—", "—", "—"

@app.callback(
    Output("task-table", "data"),
    Output("task-empty-state", "children"),
    Output("task-empty-state", "style"),
    Input("task-search", "value"),
    Input("task-status-filter", "value"),
    Input("task-action-message", "children")
)
def refresh_task_register(search, status_filter, action_message):
    hidden_style = {"display": "none"}
    visible_style = {
        "display": "block",
        "padding": "18px",
        "textAlign": "center",
        "color": "#64748B",
        "background": "#F8FAFC",
        "border": "1px dashed #CBD5E1",
        "borderRadius": "10px",
        "fontSize": "13px",
        "marginTop": "12px"
    }

    try:
        tasks = task_backend.list_tasks(
            search=search or "",
            task_status=status_filter or "ALL"
        )

        tasks = tasks or []

        if not tasks:
            return (
                [],
                "No tasks recorded in Coordinator Workspace yet.",
                visible_style
            )

        return tasks, "", hidden_style

    except Exception:
        return (
            [],
            "Unable to load tasks right now. Please refresh and try again.",
            visible_style
        )

@app.callback(
    Output("task-edit-id", "data"),
    Output("task-intern-selector", "value"),
    Output("task-name", "value"),
    Output("task-week", "value"),
    Output("task-assigned-date", "value"),
    Output("task-due-date", "value"),
    Output("task-completion-date", "value"),
    Output("task-status", "value"),
    Input("task-table", "selected_rows"),
    Input("task-clear-button", "n_clicks"),
    State("task-table", "data"),
    prevent_initial_call=True
)

def load_selected_task(selected_rows, clear_clicks, rows):
    if ctx.triggered_id == "task-clear-button":
        return (
            None,
            None,
            "",
            1,
            None,
            None,
            None,
            "Not Started"
        )

    if not isinstance(selected_rows, list) or not selected_rows:
        return (no_update,) * 8

    if not isinstance(rows, list):
        return (no_update,) * 8

    row_index = selected_rows[0]
    if not isinstance(row_index, int) or row_index < 0 or row_index >= len(rows):
        return (no_update,) * 8

    row = rows[row_index]
    if not isinstance(row, dict) or not row.get("task_id"):
        return (no_update,) * 8

    return (
        row.get("task_id"),
        row.get("intern_id"),
        row.get("task_name"),
        row.get("week_number", 1),
        row.get("assigned_date"),
        row.get("due_date"),
        row.get("completion_date"),
        row.get("task_status") or "Not Started"
    )


@app.callback(
    Output("task-delete-confirm", "displayed"),
    Input("task-delete-button", "n_clicks"),
    prevent_initial_call=True
)
def ask_task_delete_confirmation(clicks):
    return bool(clicks)


@app.callback(
    Output("task-action-message", "children"),
    Output("task-edit-id", "data", allow_duplicate=True),
    Output("task-table", "selected_rows", allow_duplicate=True),
    Output("task-intern-selector", "value", allow_duplicate=True),
    Output("task-name", "value", allow_duplicate=True),
    Output("task-week", "value", allow_duplicate=True),
    Output("task-assigned-date", "value", allow_duplicate=True),
    Output("task-due-date", "value", allow_duplicate=True),
    Output("task-completion-date", "value", allow_duplicate=True),
    Output("task-status", "value", allow_duplicate=True),
    Input("task-save-button", "n_clicks"),
    Input("task-delete-confirm", "submit_n_clicks"),
    State("task-edit-id", "data"),
    State("task-intern-selector", "value"),
    State("task-name", "value"),
    State("task-week", "value"),
    State("task-assigned-date", "value"),
    State("task-due-date", "value"),
    State("task-completion-date", "value"),
    State("task-status", "value"),
    State("task-table", "selected_rows"),
    State("task-table", "data"),
    prevent_initial_call=True
)

def process_task_action(
    save_clicks,
    delete_clicks,
    task_id,
    intern_id,
    task_name,
    week_number,
    assigned_date,
    due_date,
    completion_date,
    task_status,
    selected_rows,
    rows
):
    def unchanged(message):
        return (message,) + (no_update,) * 9

    def cleared_success(message):
        return (
            message,
            None,
            [],
            None,
            "",
            1,
            None,
            None,
            None,
            "Not Started"
        )

    if ctx.triggered_id == "task-save-button":
        data = {
            "task_id": task_id,
            "intern_id": intern_id,
            "task_name": task_name,
            "week_number": week_number,
            "assigned_date": assigned_date,
            "due_date": due_date,
            "completion_date": completion_date,
            "task_status": task_status
        }

        try:
            result = task_backend.save_task(data)

            if result.get("success"):
                return cleared_success(
                    f"SUCCESS: Task {result.get('task_id')} "
                    f"{result.get('action', 'saved').lower()} successfully. "
                    "The form has been cleared."
                )

            errors = result.get("errors", [])
            return unchanged("VALIDATION: " + " ".join(errors))

        except Exception:
            return unchanged(
                "Task could not be saved due to a database error. "
                "Please verify the inputs and retry."
            )

    if ctx.triggered_id == "task-delete-confirm":
        if not isinstance(selected_rows, list) or not selected_rows or not isinstance(rows, list):
            return unchanged(
                "Select a task from the register before deleting."
            )

        row_index = selected_rows[0]
        if not isinstance(row_index, int) or row_index < 0 or row_index >= len(rows):
            return unchanged(
                "The selected task is no longer available. Refresh the register."
            )

        selected = rows[row_index]
        if not isinstance(selected, dict) or not selected.get("task_id"):
            return unchanged(
                "The selected task is invalid. Refresh the register and try again."
            )

        selected_task_id = selected.get("task_id")

        try:
            result = task_backend.delete_task(
                selected_task_id,
                confirm=True
            )

            if result.get("success"):
                return cleared_success(
                    f"SUCCESS: Task {selected_task_id} deleted. "
                    "Intern task metrics have been recalculated."
                )

            errors = result.get("errors", [])
            return unchanged("DELETE FAILED: " + " ".join(errors))

        except Exception:
            return unchanged(
                "Task could not be deleted due to a database error."
            )

    return (no_update,) * 10



# ============================================================
# END PHASE 5.9 TASK MANAGEMENT CALLBACKS
# ============================================================


@app.callback(
    Output("sidebar-nav-overview", "className"),
    Output("sidebar-nav-overview", "style"),
    Output("sidebar-nav-interns", "className"),
    Output("sidebar-nav-interns", "style"),
    Output("sidebar-nav-tasks", "className"),
    Output("sidebar-nav-tasks", "style"),
    Output("sidebar-nav-certificates", "className"),
    Output("sidebar-nav-certificates", "style"),
    Output("sidebar-nav-reports", "className"),
    Output("sidebar-nav-reports", "style"),
    Output("sidebar-nav-import", "className"),
    Output("sidebar-nav-import", "style"),
    Input("nexora-main-tabs", "value")
)
def sync_sidebar_active_state(active_tab):
    keys = ("overview", "interns", "tasks", "certificates", "reports", "import")

    active_style = {
        "background": "linear-gradient(135deg, #2563EB, #06B6D4)",
        "color": "#FFFFFF",
        "boxShadow": "0 6px 16px rgba(37, 99, 235, 0.22)",
        "fontWeight": "600"
    }

    inactive_style = {
        "background": "transparent",
        "color": "#64748B",
        "boxShadow": "none",
        "fontWeight": "500"
    }

    results = []
    for key in keys:
        is_active = key == active_tab
        results.extend([
            "nav-item active" if is_active else "nav-item",
            active_style if is_active else inactive_style
        ])

    return tuple(results)


@app.callback(
    Output("nexora-main-tabs", "value"),
    Input("sidebar-nav-overview", "n_clicks"),
    Input("sidebar-nav-interns", "n_clicks"),
    Input("sidebar-nav-tasks", "n_clicks"),
    Input("sidebar-nav-certificates", "n_clicks"),
    Input("sidebar-nav-reports", "n_clicks"),
    Input("sidebar-nav-import", "n_clicks"),
    prevent_initial_call=True
)
def navigate_from_sidebar(*_clicks):
    tab_by_sidebar_id = {
        "sidebar-nav-overview": "overview",
        "sidebar-nav-interns": "interns",
        "sidebar-nav-tasks": "tasks",
        "sidebar-nav-certificates": "certificates",
        "sidebar-nav-reports": "reports",
        "sidebar-nav-import": "import"
    }

    selected = tab_by_sidebar_id.get(ctx.triggered_id)
    return selected if selected else no_update



# ============================================================
# PHASE 5.10 — DATA IMPORT CALLBACKS
# ============================================================

@app.callback(
    Output("import-preview-store", "data"),
    Output("import-preview-summary", "children"),
    Output("import-preview-table", "data"),
    Output("import-preview-table", "columns"),
    Output("import-error-table", "data"),
    Output("import-error-table", "columns"),
    Output("import-commit-button", "disabled"),
    Output("import-file-name", "children"),
    Input("import-preview-button", "n_clicks"),
    State("import-upload", "contents"),
    State("import-upload", "filename"),
    State("import-dataset", "value"),
    prevent_initial_call=True
)
def phase510_preview_import(n_clicks, contents, filename, dataset):
    if not contents or not filename:
        return (
            None,
            html.Div("Please upload a CSV or Excel file first.",
                     style={"color": "#B91C1C"}),
            [], [], [], [], True, "No file selected"
        )

    try:
        frame = import_backend.read_upload(contents, filename)
        result = import_backend.validate_frame(frame, dataset, DB_PATH)

        preview_rows = []
        for item in result["records"][:100]:
            row = dict(item["data"])
            row["_row_status"] = "Valid" if not item["errors"] else "Invalid"
            preview_rows.append(row)

        preview_columns = (
            [{"name": c.replace("_", " ").title(), "id": c}
             for c in preview_rows[0].keys()]
            if preview_rows else []
        )

        error_rows = result["errors"]
        error_columns = [
            {"name": "File Row", "id": "row"},
            {"name": "Validation Message", "id": "message"}
        ]

        summary = html.Div(
            [
                html.H3("Validation Summary",
                        style={"color": COLORS["text"]}),
                html.Div(
                    [
                        html.Div(
                            [html.Div("Total Rows"), html.H2(str(len(result["records"])))],
                            style={"padding": "14px", "background": "#F1F5F9",
                                   "borderRadius": "10px", "flex": "1"}
                        ),
                        html.Div(
                            [html.Div("Valid Rows"), html.H2(str(result["valid_count"]),
                                                              style={"color": "#0F9D78"})],
                            style={"padding": "14px", "background": "#ECFDF5",
                                   "borderRadius": "10px", "flex": "1"}
                        ),
                        html.Div(
                            [html.Div("Invalid Rows"), html.H2(str(result["invalid_count"]),
                                                                style={"color": "#DC2626"})],
                            style={"padding": "14px", "background": "#FEF2F2",
                                   "borderRadius": "10px", "flex": "1"}
                        ),
                        html.Div(
                            [html.Div("Duplicates"), html.H2(str(result["duplicate_count"]))],
                            style={"padding": "14px", "background": "#FFF7ED",
                                   "borderRadius": "10px", "flex": "1"}
                        )
                    ],
                    style={"display": "flex", "gap": "12px", "flexWrap": "wrap"}
                ),
                html.P(
                    "Import is enabled only when every row passes validation.",
                    style={"color": COLORS["muted"], "fontSize": "13px"}
                )
            ]
        )

        store_data = {
            "dataset": dataset,
            "filename": filename,
            "validation": result
        }

        enabled = result["valid_count"] > 0 and result["invalid_count"] == 0

        return (
            store_data, summary, preview_rows, preview_columns,
            error_rows, error_columns, not enabled, filename
        )

    except Exception as exc:
        return (
            None,
            html.Div(
                f"Could not process file: {str(exc)}",
                style={"color": "#B91C1C"}
            ),
            [], [], [], [], True, filename
        )


@app.callback(
    Output("import-result", "children"),
    Input("import-commit-button", "n_clicks"),
    State("import-preview-store", "data"),
    prevent_initial_call=True
)
def phase510_commit_import(n_clicks, preview_data):
    if not preview_data:
        return html.Div("Please preview and validate a file first.",
                        style={"color": "#B91C1C"})

    try:
        result = import_backend.commit_import(
            preview_data["validation"],
            preview_data["dataset"],
            DB_PATH
        )

        return html.Div(
            f"Successfully imported {result['imported']} "
            f"{result['dataset']} records into Workspace. "
            "Refresh the relevant dashboard tab to view updated data.",
            style={"color": "#0F9D78"}
        )

    except Exception as exc:
        return html.Div(
            f"Import failed safely: {str(exc)}",
            style={"color": "#B91C1C"}
        )



server = app.server

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=False)
