
import streamlit as st
import plotly.graph_objects as go



def apply_styles():

    st.markdown("""
    <style>

    /* MAIN APPLICATION */

    .stApp {
        background-color: #FFFFFF;
        color: #102D24;
    }

    .block-container {
        max-width: 1440px;
        padding-top: 3rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        color: #102D24;
        letter-spacing: -0.8px;
        font-weight: 650;
    }

    /* SIDEBAR */

    [data-testid="stSidebar"] {
        background: #F8FAF9;
        border-right: 1px solid #E2E8E5;
    }

    [data-testid="stSidebar"] [role="radiogroup"] {
        gap: 6px;
    }

    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 11px 14px;
        border-radius: 8px;
        transition: background 0.2s ease;
    }

    [data-testid="stSidebar"] [role="radiogroup"]
    label:hover {
        background: #ECFDF5;
    }

    [data-testid="stSidebar"] [role="radiogroup"]
    label:has(input:checked) {
        background: #DCFCE7;
        border-left: 3px solid #047857;
    }

    /* MINIMAL METRICS */

    [data-testid="stMetric"] {
        background: transparent;
        border: 1px solid #E2E8E5;
        border-radius: 12px;
        padding: 18px 20px;
        min-height: 100px;
        box-shadow: none;
    }

    [data-testid="stMetricValue"] {
        font-size: clamp(24px, 3vw, 36px);
        font-weight: 650;
        color: #102D24;
        letter-spacing: -1px;
    }

    [data-testid="stMetricLabel"] {
        color: #64748B;
        font-size: 13px;
    }

    /* BUTTONS */

    .stButton > button,
    .stDownloadButton > button {
        border-radius: 8px;
        font-weight: 600;
        min-height: 44px;
        transition: all 0.2s ease;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        border-color: #047857;
    }

    .stButton > button:focus-visible,
    .stDownloadButton > button:focus-visible {
        outline: 2px solid #047857;
        outline-offset: 3px;
    }

    /* TABLES AND IMAGES */

    [data-testid="stDataFrame"] {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #E2E8E5;
    }

    [data-testid="stImage"] img {
        border-radius: 12px;
    }

    /* PAGE HEADER */

    .sp-page-header {
        padding: 8px 0 24px 0;
        margin-bottom: 24px;
        border-bottom: 1px solid #E2E8E5;
    }

    .sp-eyebrow {
        color: #047857;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 2px;
        margin-bottom: 12px;
    }

    .sp-page-title {
        color: #102D24;
        font-size: clamp(28px, 4vw, 42px);
        font-weight: 700;
        letter-spacing: -1.5px;
        line-height: 1.15;
        margin-bottom: 12px;
    }

    .sp-description {
        color: #64748B;
        font-size: 15px;
        line-height: 1.7;
    }

    /* HERO SECTION */

    .sp-hero {
        background: #F0FDF4;
        border: 1px solid #D1FAE5;
        border-radius: 18px;
        padding: 36px;
        margin-bottom: 24px;
        box-shadow: none;
    }

    /* FEATURE SECTIONS */

    .sp-feature {
        background: #FFFFFF;
        border: 1px solid #E2E8E5;
        border-radius: 12px;
        padding: 24px;
        min-height: 145px;
        margin-bottom: 12px;
        box-shadow: 0 2px 8px rgba(16,45,36,0.03);
    }

    .sp-feature-title {
        color: #047857;
        font-size: 17px;
        font-weight: 650;
        margin-bottom: 10px;
    }

    .sp-feature-description {
        color: #64748B;
        font-size: 14px;
        line-height: 1.7;
    }

    /* MOBILE RESPONSIVENESS */

    @media (max-width: 768px) {

        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
            padding-top: 2rem;
        }

        [data-testid="stMetric"] {
            padding: 14px;
            min-height: 85px;
        }

        .sp-hero {
            padding: 22px;
        }

        .sp-feature {
            padding: 18px;
            min-height: auto;
        }

        .sp-page-title {
            font-size: 28px;
        }
    }

    

    /* UNUSED SIDEBAR */

    [data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="stSidebarCollapseButton"],
    [data-testid="collapsedControl"] {
        display: none !important;
    }



/* SMARTPARK_CONSOLIDATED_START */

html {
    font-size: 16px;
}

.stApp {
    background: #FFFFFF;
    color: #102D24;
}

.block-container {
    width: 100%;
    max-width: 1440px;
    padding: 2.5rem 2rem 3rem;
    margin: 0 auto;
}

.sp-page-header {
    padding: 8px 0 24px;
    margin-bottom: 24px;
}

.sp-page-title {
    font-size: clamp(28px, 3vw, 40px);
    line-height: 1.2;
}

.sp-description {
    font-size: 15px;
    color: #475569;
    line-height: 1.7;
}

.sp-metric-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 24px;
    margin: 16px 0 24px;
}

.sp-metric-item {
    min-width: 0;
    padding: 16px 4px;
}

.sp-metric-label {
    font-size: 14px;
    color: #475569;
    font-weight: 500;
}

.sp-metric-number {
    font-size: clamp(28px, 3vw, 42px);
    font-weight: 700;
    line-height: 1.3;
    margin-top: 8px;
    font-variant-numeric: tabular-nums;
}

.stButton button,
.stDownloadButton button,
[data-testid="stPopover"] button {
    border-radius: 5px !important;
    min-height: 42px;
    font-weight: 500;
    box-shadow: none;
}

[data-testid="stPopoverBody"] {
    background: #FFFFFF;
    border: 1px solid #E2E8E5;
    border-radius: 6px;
    padding: 12px;
}

[data-testid="stImage"] img {
    border-radius: 8px;
}

[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"] {
    display: none !important;
}

@media (max-width: 900px) {

    .block-container {
        padding: 2rem 1.25rem;
    }

    .sp-metric-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px;
    }
}

@media (max-width: 480px) {

    .block-container {
        padding: 1.5rem 1rem;
    }

    .sp-page-title {
        font-size: 26px;
    }

    .sp-metric-grid {
        gap: 12px;
    }

    .sp-metric-number {
        font-size: 28px;
    }
}

/* SMARTPARK_CONSOLIDATED_END */

</style>
    """, unsafe_allow_html=True)


def page_header(title, description):

    from html import escape

    html = (
        '<div class="sp-page-header">'
        '<div class="sp-eyebrow">SMARTPARK AI</div>'
        f'<div class="sp-page-title">'
        f'{escape(str(title))}</div>'
        f'<div class="sp-description">'
        f'{escape(str(description))}</div>'
        '</div>'
    )

    st.markdown(html, unsafe_allow_html=True)


def parking_metrics(summary):

    metrics = [
        ("Total spaces", "total_slots", "#102D24"),
        ("Available", "available_count", "#047857"),
        ("Occupied", "occupied_count", "#B91C1C"),
        ("Uncertain", "uncertain_count", "#92400E")
    ]

    cards = []

    for label, key, color in metrics:

        value = int(summary[key])

        cards.append(
            '<div class="sp-metric-item">'
            f'<div class="sp-metric-label">{label}</div>'
            f'<div class="sp-metric-number" '
            f'style="color:{color}">{value}</div>'
            f'<div style="height:2px;'
            f'background:{color};margin-top:12px;"></div>'
            '</div>'
        )

    st.html(
        '<div class="sp-metric-grid">'
        + "".join(cards)
        + '</div>'
    )


def occupancy_chart(summary):

    values = [
        summary["available_count"],
        summary["occupied_count"],
        summary["uncertain_count"]
    ]

    total = sum(values)

    center_text = (
        f"{float(summary['occupancy_rate']):.1f}%"
        "<br>Occupied"
        if total > 0 else "No data"
    )

    figure = go.Figure(
        data=[
            go.Pie(
                labels=[
                    "Available",
                    "Occupied",
                    "Uncertain"
                ],
                values=values,
                hole=0.78,
                marker=dict(
                    colors=[
                        "#059669",
                        "#EF4444",
                        "#F59E0B"
                    ],
                    line=dict(
                        color="#FFFFFF",
                        width=3
                    )
                ),
                sort=False,
                textinfo="none",
                hovertemplate=(
                    "%{label}: %{value}"
                    "<extra></extra>"
                )
            )
        ]
    )

    figure.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Inter, Arial, sans-serif",
            color="#475569",
            size=13
        ),
        height=320,
        margin=dict(l=15, r=15, t=15, b=20),
        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.05
        ),
        annotations=[
            dict(
                text=center_text,
                x=0.5,
                y=0.5,
                font=dict(
                    size=20,
                    color="#102D24"
                ),
                showarrow=False
            )
        ]
    )

    return figure


def parking_grid(results):

    from html import escape

    styles = {
        "Available": {
            "background": "#ECFDF5",
            "border": "#A7F3D0",
            "text": "#047857",
            "icon": "P"
        },
        "Occupied": {
            "background": "#FEF2F2",
            "border": "#FECACA",
            "text": "#B91C1C",
            "icon": "&#9632;"
        },
        "Uncertain": {
            "background": "#FFFBEB",
            "border": "#FDE68A",
            "text": "#92400E",
            "icon": "?"
        }
    }

    fallback = {
        "background": "#F8FAFC",
        "border": "#CBD5E1",
        "text": "#475569",
        "icon": "?"
    }

    if not results:
        st.info("No parking spaces to display.")
        return

    cards = []

    for result in results:

        raw_id = str(result["slot_id"])

        if raw_id.isdigit():
            raw_id = f"P{int(raw_id):02d}"
        elif not raw_id.upper().startswith("P"):
            raw_id = "P" + raw_id

        slot_id = escape(raw_id)
        status = str(result["status"])
        safe_status = escape(status)

        style = styles.get(status, fallback)

        card = (
            f'<div title="{slot_id}: {safe_status}" '
            f'style="'
            f'background:{style["background"]};'
            f'border:1px solid {style["border"]};'
            f'color:{style["text"]};'
            'border-radius:10px;'
            'padding:16px 6px;'
            'text-align:center;'
            'min-height:100px;'
            'box-sizing:border-box;'
            '">'
            '<div style="'
            'font-size:22px;'
            'font-weight:700;'
            'margin-bottom:6px;'
            '">'
            f'{style["icon"]}</div>'
            '<div style="'
            'font-size:15px;'
            'font-weight:700;'
            'color:#102D24;'
            '">'
            f'{slot_id}</div>'
            '<div style="'
            'font-size:11px;'
            'margin-top:4px;'
            'font-weight:500;'
            '">'
            f'{safe_status}</div>'
            '</div>'
        )

        cards.append(card)

    html = (
        '<div style="'
        'display:grid;'
        'grid-template-columns:'
        'repeat(auto-fill,minmax(90px,1fr));'
        'gap:10px;'
        'width:100%;'
        'margin-bottom:18px;'
        '">'
        + "".join(cards)
        + '</div>'
    )

    st.markdown(html, unsafe_allow_html=True)
