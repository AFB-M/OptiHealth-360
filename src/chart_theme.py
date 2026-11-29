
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
    """Apply consistent OptiHealth 360 chart styling."""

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
                title_font=dict(size=16, color="#FFFFFF"),
                tickfont=dict(size=12, color="#E5E7EB"),
                gridcolor="#374151",
                zerolinecolor="#4B5563",
                linecolor="#6B7280",
            ),

            yaxis=dict(
                title_font=dict(size=16, color="#FFFFFF"),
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


def style_chart(fig):
    """Force visible axis titles on an individual Plotly figure."""

    if isinstance(fig, go.Figure):
        fig.update_xaxes(
            title_font=dict(
                family="Arial, sans-serif",
                size=16,
                color="#FFFFFF",
            ),
            automargin=True,
        )

        fig.update_yaxes(
            title_font=dict(
                family="Arial, sans-serif",
                size=16,
                color="#FFFFFF",
            ),
            automargin=True,
        )

    return fig


def install_plotly_chart_styling(st):
    """
    Apply axis-title styling automatically whenever
    Streamlit displays a Plotly chart.
    """

    original_plotly_chart = st.plotly_chart

    # Prevent the function from being wrapped more than once.
    if getattr(original_plotly_chart, "_optihealth_styled", False):
        return

    def styled_plotly_chart(*args, **kwargs):

        # Support both positional and keyword figure arguments.
        fig = args[0] if args else kwargs.get("figure_or_data")

        if isinstance(fig, go.Figure):
            style_chart(fig)

        elif isinstance(fig, (list, tuple)):
            for item in fig:
                if isinstance(item, go.Figure):
                    style_chart(item)

        return original_plotly_chart(*args, **kwargs)

    styled_plotly_chart._optihealth_styled = True

    st.plotly_chart = styled_plotly_chart
