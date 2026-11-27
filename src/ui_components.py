
import streamlit as st
import plotly.graph_objects as go



def apply_styles():

    st.markdown("""
    <style>

    .stApp {
        background-color: #0B1120;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    h1, h2, h3 {
        letter-spacing: -0.5px;
    }

    [data-testid="stSidebar"] {
        background: #111C2E;
        border-right: 1px solid #263449;
    }

    [data-testid="stSidebar"] [role="radiogroup"] {
        gap: 5px;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 10px 12px;
        border-radius: 8px;
        transition: background 0.2s ease;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: #1E293B;
    }

    [data-testid="stSidebar"] [role="radiogroup"]
    label:has(input:checked) {
        background: #164E63;
        border-left: 3px solid #22D3EE;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(
            135deg, #1E293B, #162234
        );
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 20px;
        min-height: 110px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }

    [data-testid="stMetricValue"] {
        font-size: clamp(22px, 2.5vw, 32px);
        font-weight: 700;
        color: #F8FAFC;
    }

    [data-testid="stMetricLabel"] {
        color: #CBD5E1;
    }

    .stButton > button,
    .stDownloadButton > button {
        border-radius: 9px;
        font-weight: 600;
        min-height: 44px;
        transition: all 0.2s ease;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        border-color: #22D3EE;
    }

    [data-testid="stDataFrame"] {
        border-radius: 10px;
        overflow: hidden;
    }

    [data-testid="stImage"] img {
        border-radius: 10px;
    }

    .sp-page-header {
        padding: 5px 0 20px 0;
        margin-bottom: 18px;
        border-bottom: 1px solid #334155;
    }

    .sp-eyebrow {
        color: #22D3EE;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2px;
        margin-bottom: 8px;
    }

    .sp-page-title {
        color: #F8FAFC;
        font-size: clamp(26px, 4vw, 38px);
        font-weight: 750;
        line-height: 1.2;
        margin-bottom: 8px;
    }

    .sp-description {
        color: #94A3B8;
        font-size: 15px;
    }

    .sp-hero {
        background: linear-gradient(
            120deg, #123047, #17243A
        );
        border: 1px solid #155E75;
        border-radius: 16px;
        padding: 28px;
        margin-bottom: 18px;
    }

    .sp-feature {
        background: #1E293B;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 20px;
        min-height: 145px;
        margin-bottom: 12px;
    }

    .sp-feature-title {
        color: #22D3EE;
        font-size: 17px;
        font-weight: 650;
        margin-bottom: 8px;
    }

    .sp-feature-description {
        color: #CBD5E1;
        font-size: 14px;
        line-height: 1.6;
    }

    @media (max-width: 768px) {

        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }

        [data-testid="stMetric"] {
            padding: 12px;
            min-height: 85px;
        }

        .sp-hero {
            padding: 18px;
        }

    }

    </style>
    """, unsafe_allow_html=True)


def page_header(title, description):

    from html import escape

    html = (
        '<div class="sp-page-header">'
        '<div class="sp-eyebrow">'
        'SMARTPARK AI / INTELLIGENT PARKING'
        '</div>'
        f'<div class="sp-page-title">{escape(title)}</div>'
        f'<div class="sp-description">'
        f'{escape(description)}</div>'
        '</div>'
    )

    st.markdown(html, unsafe_allow_html=True)


def parking_metrics(summary):

    columns = st.columns(4)

    metrics = [
        ("Total Slots", "total_slots"),
        ("Available", "available_count"),
        ("Occupied", "occupied_count"),
        ("Uncertain", "uncertain_count")
    ]

    for column, (label, key) in zip(
        columns, metrics
    ):
        column.metric(label, summary[key])


def occupancy_chart(summary):

    figure = go.Figure(
        data=[
            go.Pie(
                labels=[
                    "Available",
                    "Occupied",
                    "Uncertain"
                ],
                values=[
                    summary["available_count"],
                    summary["occupied_count"],
                    summary["uncertain_count"]
                ],
                hole=0.72,
                marker=dict(
                    colors=[
                        "#22C55E",
                        "#EF4444",
                        "#EAB308"
                    ]
                ),
                sort=False
            )
        ]
    )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=340,
        margin=dict(l=10, r=10, t=20, b=20),
        legend=dict(orientation="h"),
        annotations=[
            dict(
                text=(
                    f"{summary['occupancy_rate']}%"
                    "<br>Occupied"
                ),
                x=0.5,
                y=0.5,
                font=dict(size=19),
                showarrow=False
            )
        ]
    )

    return figure


def parking_grid(results):

    from html import escape

    colors = {
        "Available": "#22C55E",
        "Occupied": "#EF4444",
        "Uncertain": "#EAB308"
    }

    if not results:
        st.info("No parking slots to display.")
        return

    cards = []

    for result in results:

        slot_id = escape(str(result["slot_id"]))
        status = str(result["status"])
        safe_status = escape(status)
        color = colors.get(status, "#94A3B8")

        card = (
            f'<div title="Slot {slot_id}: {safe_status}" '
            f'style="'
            f'border:1px solid {color};'
            f'background:{color}22;'
            f'color:{color};'
            f'padding:14px 4px;'
            f'border-radius:8px;'
            f'text-align:center;'
            f'font-weight:600;'
            f'min-height:60px;'
            f'">'
            f'<div style="font-size:16px;">P{slot_id}</div>'
            f'<div style="font-size:10px;margin-top:4px;">'
            f'{safe_status}</div>'
            f'</div>'
        )

        cards.append(card)

    html = (
        '<div style="'
        'display:grid;'
        'grid-template-columns:'
        'repeat(auto-fill,minmax(85px,1fr));'
        'gap:8px;'
        'width:100%;'
        'margin-bottom:15px;'
        '">'
        + "".join(cards)
        + '</div>'
    )

    st.markdown(
        html,
        unsafe_allow_html=True
    )
