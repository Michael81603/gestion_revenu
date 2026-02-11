import streamlit as st

PALETTE = {
    "bg": "#0B1220",
    "card": "#111B2E",
    "primary": "#2563EB",
    "success": "#22C55E",
    "warn": "#F59E0B",
    "text": "#E5E7EB",
    "muted": "#94A3B8",
    "border": "rgba(255,255,255,0.08)",
}

def inject_css():
    st.markdown(f"""
    <style>
        .block-container {{
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            max-width: 1200px;
        }}
        .k-card {{
            background: {PALETTE["card"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 18px;
            padding: 16px 16px 10px 16px;
            box-shadow: 0 12px 30px rgba(0,0,0,0.25);
        }}
        .k-title {{
            font-size: 1.1rem;
            font-weight: 700;
            margin-bottom: 0.35rem;
        }}
        .k-sub {{
            color: {PALETTE["muted"]};
            font-size: 0.9rem;
        }}
        .k-pill {{
            display:inline-block;
            padding: 4px 10px;
            border-radius: 999px;
            border: 1px solid {PALETTE["border"]};
            background: rgba(37,99,235,0.12);
            color: {PALETTE["text"]};
            font-size: 0.85rem;
            margin-right: 6px;
        }}
        .k-good {{
            background: rgba(34,197,94,0.12);
        }}
        .k-warn {{
            background: rgba(245,158,11,0.12);
        }}
        div[data-testid="stMetric"] {{
            background: {PALETTE["card"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 18px;
            padding: 14px;
        }}
        /* Hide Streamlit top bar / Deploy button */
        header {{ visibility: hidden; }}
        div[data-testid="stToolbar"] {{ visibility: hidden; height: 0; }}
        div[data-testid="stDecoration"] {{ display: none; }}
        #MainMenu {{ visibility: hidden; }}
        footer {{ visibility: hidden; }}
    </style>
    """, unsafe_allow_html=True)

def card(title: str, subtitle: str = "", pills=None):
    pills = pills or []
    pill_html = "".join([f'<span class="k-pill {cls}">{txt}</span>' for txt, cls in pills])
    st.markdown(
        f"""<div class="k-card">
        <div class="k-title">{title}</div>
        <div class="k-sub">{subtitle}</div>
        <div style="margin-top:10px;">{pill_html}</div>
        </div>""",
        unsafe_allow_html=True,
    )
