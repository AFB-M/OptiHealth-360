
import plotly.graph_objects as go
import plotly.io as pio


CHART_COLORS = [
    "#38BDF8",  # Bright blue
    "#2DD4BF",  # Teal
    "#FBBF24",  # Amber
    "#A78BFA",  # Purple
    "#FB7185",  # Coral
    "#4ADE80",  # Green
]


def configure_plotly_theme():
    """Apply consistent OptiHealth 360 styling to Plotly charts."""

    pio.templates["optihealth_dark"] = go.layout.Template(
        layout=go.Layout(
            font=dict(
                family="Arial, sans-serif",
                size=13,
                color="#E5E7EB",
            ),

            colorway=CHART_COLORS,

            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",

            title=dict(
                font=dict(
                    size=18,
                    color="#FFFFFF",
                ),
            ),

            xaxis=dict(
                title_font=dict(size=14, color="#F9FAFB"),
                tickfont=dict(size=12, color="#E5E7EB"),
                gridcolor="#374151",
                zerolinecolor="#4B5563",
                linecolor="#6B7280",
            ),

            yaxis=dict(
                title_font=dict(size=14, color="#F9FAFB"),
                tickfont=dict(size=12, color="#E5E7EB"),
                gridcolor="#374151",
                zerolinecolor="#4B5563",
                linecolor="#6B7280",
            ),

            legend=dict(
                font=dict(size=12, color="#F9FAFB"),
                bgcolor="rgba(0,0,0,0)",
            ),

            hoverlabel=dict(
                bgcolor="#111827",
                bordercolor="#4B5563",
                font=dict(
                    color="#FFFFFF",
                    size=13,
                ),
            ),
        )
    )

    pio.templates.default = "optihealth_dark"