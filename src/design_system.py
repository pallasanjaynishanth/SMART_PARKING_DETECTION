"""SmartPark AI - Premium Minimal Design System."""

COLORS = {
    "background": "#FFFFFF",
    "surface": "#F8FAF9",
    "primary": "#047857",
    "primary_hover": "#065F46",
    "primary_light": "#ECFDF5",
    "heading": "#102D24",
    "text": "#334155",
    "muted": "#64748B",
    "border": "#E2E8E5",

    "available": "#22C55E",
    "available_light": "#DCFCE7",

    "occupied": "#EF4444",
    "occupied_light": "#FEE2E2",

    "uncertain": "#F59E0B",
    "uncertain_light": "#FEF3C7",

    "route": "#0284C7"
}

TYPOGRAPHY = {
    "font_family": "Inter, Arial, sans-serif",
    "heading_large": "40px",
    "heading_medium": "28px",
    "heading_small": "20px",
    "body": "15px",
    "caption": "12px"
}

SPACING = {
    "xs": "4px",
    "sm": "8px",
    "md": "16px",
    "lg": "24px",
    "xl": "32px",
    "xxl": "48px"
}

RADIUS = {
    "small": "6px",
    "medium": "12px",
    "large": "18px",
    "pill": "5px"
}

SHADOWS = {
    "small": "0 2px 8px rgba(16, 45, 36, 0.04)",
    "medium": "0 6px 20px rgba(16, 45, 36, 0.06)"
}

STATUS_COLORS = {
    0: COLORS["available"],
    1: COLORS["occupied"],
    -1: COLORS["uncertain"]
}

STATUS_LABELS = {
    0: "Available",
    1: "Occupied",
    -1: "Uncertain"
}
