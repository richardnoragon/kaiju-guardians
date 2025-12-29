"""
Dashboard Generator - Unified Feedback Analysis Dashboard

Generates comprehensive HTML dashboards combining:
- Sentiment analysis
- Severity analysis
- Feature voting
- UX metrics visualization

Features:
- Responsive HTML templates
- Configurable sections
- Auto-refresh support
- Export to file
"""

from __future__ import annotations

import html
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

LOGGER = logging.getLogger(__name__)

# Import sibling modules
try:
    from .feature_voting import FeatureStatus, FeatureVotingSystem
    from .sentiment_analyzer import SentimentAnalyzer, SentimentCategory
    from .severity_analyzer import SeverityAnalyzer
    from .ux_metrics import PLOTLY_AVAILABLE, UXMetricsVisualizer

    MODULES_AVAILABLE = True
except ImportError:
    MODULES_AVAILABLE = False
    LOGGER.warning("Some dashboard modules not available")


class DashboardSection(str, Enum):
    """Dashboard sections."""

    SUMMARY = "summary"
    SENTIMENT = "sentiment"
    SEVERITY = "severity"
    FEATURE_VOTING = "feature_voting"
    UX_METRICS = "ux_metrics"
    ALERTS = "alerts"
    TRENDS = "trends"


class DashboardTheme(str, Enum):
    """Dashboard color themes."""

    LIGHT = "light"
    DARK = "dark"
    KAIJU = "kaiju"  # Custom game-themed


@dataclass(slots=True)
class DashboardConfig:
    """Configuration for dashboard generation."""

    title: str = "Kaiju Guardians - Feedback Dashboard"
    sections: List[DashboardSection] = field(
        default_factory=lambda: list(DashboardSection)
    )
    theme: DashboardTheme = DashboardTheme.LIGHT
    refresh_interval_seconds: int = 0  # 0 = no auto-refresh
    include_charts: bool = True
    include_raw_data: bool = False
    days_lookback: int = 7


class DashboardGenerator:
    """
    Generates HTML dashboards for feedback analysis.

    Features:
    - Combine multiple data sources
    - Responsive design
    - Customizable sections
    - Export capabilities
    """

    def __init__(
        self,
        config: Optional[DashboardConfig] = None,
        output_dir: Optional[Path | str] = None,
    ) -> None:
        self._config = config or DashboardConfig()
        self._output_dir = Path(output_dir) if output_dir else Path(".")

        # Data sources (injected)
        self._sentiment_analyzer: Optional[SentimentAnalyzer] = None
        self._severity_analyzer: Optional[SeverityAnalyzer] = None
        self._feature_voting: Optional[FeatureVotingSystem] = None
        self._ux_metrics: Optional[UXMetricsVisualizer] = None

        # Custom section renderers
        self._custom_sections: Dict[str, Callable[[], str]] = {}

    # ------------------------------------------------------------------
    # Data Source Configuration
    # ------------------------------------------------------------------

    def set_sentiment_analyzer(self, analyzer: SentimentAnalyzer) -> None:
        """Set the sentiment analyzer data source."""
        self._sentiment_analyzer = analyzer

    def set_severity_analyzer(self, analyzer: SeverityAnalyzer) -> None:
        """Set the severity analyzer data source."""
        self._severity_analyzer = analyzer

    def set_feature_voting(self, voting: FeatureVotingSystem) -> None:
        """Set the feature voting data source."""
        self._feature_voting = voting

    def set_ux_metrics(self, metrics: UXMetricsVisualizer) -> None:
        """Set the UX metrics data source."""
        self._ux_metrics = metrics

    def register_custom_section(
        self,
        section_id: str,
        renderer: Callable[[], str],
    ) -> None:
        """Register a custom section renderer."""
        self._custom_sections[section_id] = renderer

    # ------------------------------------------------------------------
    # HTML Generation
    # ------------------------------------------------------------------

    def generate(self) -> str:
        """Generate the complete dashboard HTML."""
        sections_html = []

        for section in self._config.sections:
            html_content = self._render_section(section)
            if html_content:
                sections_html.append(html_content)

        # Add custom sections
        for section_id, renderer in self._custom_sections.items():
            try:
                html_content = renderer()
                if html_content:
                    sections_html.append(html_content)
            except Exception as e:
                LOGGER.error("Failed to render custom section %s: %s", section_id, e)

        return self._wrap_in_template("\n".join(sections_html))

    def generate_to_file(
        self,
        filename: Optional[str] = None,
    ) -> Path:
        """Generate dashboard and save to file."""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"dashboard_{timestamp}.html"

        output_path = self._output_dir / filename
        self._output_dir.mkdir(parents=True, exist_ok=True)

        dashboard_html = self.generate()
        output_path.write_text(dashboard_html, encoding="utf-8")

        LOGGER.info("Dashboard generated: %s", output_path)
        return output_path

    def _render_section(self, section: DashboardSection) -> str:
        """Render a dashboard section."""
        if section == DashboardSection.SUMMARY:
            return self._render_summary()
        elif section == DashboardSection.SENTIMENT:
            return self._render_sentiment()
        elif section == DashboardSection.SEVERITY:
            return self._render_severity()
        elif section == DashboardSection.FEATURE_VOTING:
            return self._render_feature_voting()
        elif section == DashboardSection.UX_METRICS:
            return self._render_ux_metrics()
        elif section == DashboardSection.ALERTS:
            return self._render_alerts()
        elif section == DashboardSection.TRENDS:
            return self._render_trends()
        return ""

    def _render_summary(self) -> str:
        """Render summary section."""
        stats = []

        if self._sentiment_analyzer:
            report = self._sentiment_analyzer.get_summary_report()
            stats.append(
                self._stat_card(
                    "Total Feedback",
                    str(report.get("total_analyzed", 0)),
                    "📊",
                )
            )

            pos_pct = report.get("sentiment_distribution", {}).get("positive", 0) * 100
            stats.append(
                self._stat_card(
                    "Positive Sentiment",
                    f"{pos_pct:.1f}%",
                    "😊",
                    self._sentiment_color(pos_pct),
                )
            )

        if self._severity_analyzer:
            dist = self._severity_analyzer.get_severity_distribution()
            critical_pct = getattr(dist, "critical_percent", 0)
            stats.append(
                self._stat_card(
                    "Critical Bugs",
                    f"{critical_pct:.1f}%",
                    "🔴",
                    "danger" if critical_pct > 10 else "success",
                )
            )

        if self._feature_voting:
            pending = len(
                self._feature_voting.get_features_by_status(FeatureStatus.PENDING)
            )
            stats.append(
                self._stat_card(
                    "Pending Features",
                    str(pending),
                    "📝",
                )
            )

        if self._ux_metrics:
            report = self._ux_metrics.export_metrics_report()
            total = report.get("total_metrics", 0)
            stats.append(
                self._stat_card(
                    "UX Data Points",
                    str(total),
                    "📈",
                )
            )

        return f"""
        <section class="dashboard-section" id="summary">
            <h2>📊 Dashboard Summary</h2>
            <div class="stats-grid">
                {"".join(stats)}
            </div>
            <p class="generated-time">Generated: {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}</p>
        </section>
        """

    def _render_sentiment(self) -> str:
        """Render sentiment analysis section."""
        if not self._sentiment_analyzer:
            return self._empty_section(
                "Sentiment Analysis", "No sentiment data available"
            )

        report = self._sentiment_analyzer.get_summary_report()
        dist = report.get("sentiment_distribution", {})

        # Bar chart representation
        bars = []
        colors = {
            "very_positive": "#22c55e",
            "positive": "#84cc16",
            "neutral": "#6b7280",
            "negative": "#f97316",
            "very_negative": "#ef4444",
        }

        for sentiment, percent in dist.items():
            width = percent * 100
            color = colors.get(sentiment, "#6b7280")
            bars.append(
                f"""
                <div class="sentiment-bar">
                    <span class="label">{sentiment.replace('_', ' ').title()}</span>
                    <div class="bar" style="width: {width}%; background-color: {color};"></div>
                    <span class="value">{width:.1f}%</span>
                </div>
            """
            )

        # Top emotions
        emotions = report.get("top_emotions", [])[:5]
        emotion_list = "".join(
            [f"<li>{e['emotion'].title()}: {e['count']}</li>" for e in emotions]
        )

        return f"""
        <section class="dashboard-section" id="sentiment">
            <h2>😊 Sentiment Analysis</h2>
            <div class="two-column">
                <div class="column">
                    <h3>Distribution</h3>
                    <div class="sentiment-bars">
                        {"".join(bars)}
                    </div>
                </div>
                <div class="column">
                    <h3>Top Emotions</h3>
                    <ul class="emotion-list">
                        {emotion_list}
                    </ul>
                    <p>Avg Score: {report.get('average_score', 0):.2f}</p>
                </div>
            </div>
        </section>
        """

    def _render_severity(self) -> str:
        """Render severity analysis section."""
        if not self._severity_analyzer:
            return self._empty_section(
                "Severity Analysis", "No severity data available"
            )

        dist = self._severity_analyzer.get_severity_distribution()

        severity_bars = []
        colors = {
            "critical_percent": "#ef4444",
            "high_percent": "#f97316",
            "medium_percent": "#eab308",
            "low_percent": "#22c55e",
            "trivial_percent": "#6b7280",
        }

        for attr, color in colors.items():
            val = getattr(dist, attr, 0)
            label = attr.replace("_percent", "").title()
            severity_bars.append(
                f"""
                <div class="severity-bar">
                    <span class="label">{label}</span>
                    <div class="bar" style="width: {val}%; background-color: {color};"></div>
                    <span class="value">{val:.1f}%</span>
                </div>
            """
            )

        # Priority recommendations
        recommendations = self._severity_analyzer.get_priority_recommendations(5)
        rec_list = "".join(
            [
                f"""<li class="priority-{r.priority.value}">
                <strong>{html.escape(r.bug_id)}</strong>: {html.escape(r.reason)}
            </li>"""
                for r in recommendations
            ]
        )

        return f"""
        <section class="dashboard-section" id="severity">
            <h2>🐛 Bug Severity Distribution</h2>
            <div class="two-column">
                <div class="column">
                    <h3>Distribution</h3>
                    <div class="severity-bars">
                        {"".join(severity_bars)}
                    </div>
                    <p>Total Bugs: {dist.total_bugs}</p>
                </div>
                <div class="column">
                    <h3>Priority Recommendations</h3>
                    <ul class="priority-list">
                        {rec_list if rec_list else "<li>No recommendations</li>"}
                    </ul>
                </div>
            </div>
        </section>
        """

    def _render_feature_voting(self) -> str:
        """Render feature voting section."""
        if not self._feature_voting:
            return self._empty_section(
                "Feature Voting", "No feature voting data available"
            )

        # Top features
        top_features = self._feature_voting.get_top_voted_features(10)

        feature_rows = []
        for feat in top_features:
            upvotes = len([v for v in feat.votes if v.vote_type.value == "upvote"])
            downvotes = len([v for v in feat.votes if v.vote_type.value == "downvote"])
            score = upvotes - downvotes

            feature_rows.append(
                f"""
                <tr>
                    <td>{html.escape(feat.title)}</td>
                    <td>{feat.category.value}</td>
                    <td>{feat.status.value}</td>
                    <td class="score">{score:+d}</td>
                    <td>👍 {upvotes} / 👎 {downvotes}</td>
                </tr>
            """
            )

        # Trending
        trending = self._feature_voting.get_trending_features(5)
        trending_list = "".join(
            [
                f"<li>🔥 {html.escape(f.title)} (+{f.trend_score:.1f})</li>"
                for f in trending
            ]
        )

        return f"""
        <section class="dashboard-section" id="feature-voting">
            <h2>⭐ Feature Voting</h2>
            <div class="two-column">
                <div class="column wide">
                    <h3>Top Voted Features</h3>
                    <table class="feature-table">
                        <thead>
                            <tr>
                                <th>Feature</th>
                                <th>Category</th>
                                <th>Status</th>
                                <th>Score</th>
                                <th>Votes</th>
                            </tr>
                        </thead>
                        <tbody>
                            {"".join(feature_rows) if feature_rows else "<tr><td colspan='5'>No features</td></tr>"}
                        </tbody>
                    </table>
                </div>
                <div class="column narrow">
                    <h3>🔥 Trending</h3>
                    <ul class="trending-list">
                        {trending_list if trending_list else "<li>No trending features</li>"}
                    </ul>
                </div>
            </div>
        </section>
        """

    def _render_ux_metrics(self) -> str:
        """Render UX metrics section."""
        if not self._ux_metrics:
            return self._empty_section("UX Metrics", "No UX metrics data available")

        report = self._ux_metrics.export_metrics_report()
        summaries = report.get("metric_summaries", {})

        # Metric cards
        metric_cards = []
        icons = {
            "session_duration": "⏱️",
            "fps": "🎮",
            "error_rate": "❌",
            "load_time": "⏳",
            "completion_rate": "✅",
        }

        for metric_name, data in summaries.items():
            icon = icons.get(metric_name, "📊")
            trend_icon = (
                "📈"
                if data["trend"] == "improving"
                else "📉" if data["trend"] == "degrading" else "➡️"
            )

            metric_cards.append(
                f"""
                <div class="metric-card">
                    <span class="icon">{icon}</span>
                    <span class="name">{metric_name.replace('_', ' ').title()}</span>
                    <span class="value">{data['mean']:.1f}</span>
                    <span class="trend">{trend_icon} {data['trend_change']:+.1f}%</span>
                </div>
            """
            )

        # Feature usage
        feature_usage = report.get("feature_usage", [])[:5]
        usage_list = "".join(
            [
                f"""<li>
                <strong>{html.escape(f['feature'])}</strong>: 
                {f['usage_count']} uses, {f['completion_rate']:.0f}% completion
            </li>"""
                for f in feature_usage
            ]
        )

        return f"""
        <section class="dashboard-section" id="ux-metrics">
            <h2>📈 UX Metrics</h2>
            <div class="metrics-grid">
                {"".join(metric_cards)}
            </div>
            <div class="feature-usage">
                <h3>Top Feature Usage</h3>
                <ul>{usage_list if usage_list else "<li>No usage data</li>"}</ul>
            </div>
        </section>
        """

    def _render_alerts(self) -> str:
        """Render alerts section."""
        alerts = []

        # Collect alerts from all sources
        if self._severity_analyzer:
            critical_alerts = self._severity_analyzer.check_critical_threshold()
            for alert in critical_alerts:
                alerts.append(
                    {
                        "level": "danger",
                        "source": "Severity",
                        "message": alert.message,
                    }
                )

        if self._ux_metrics:
            report = self._ux_metrics.export_metrics_report()
            for alert in report.get("alerts", []):
                alerts.append(
                    {
                        "level": alert.get("level", "warning"),
                        "source": "UX Metrics",
                        "message": alert.get("message", ""),
                    }
                )

        if not alerts:
            return f"""
            <section class="dashboard-section" id="alerts">
                <h2>🔔 Alerts</h2>
                <div class="alert alert-success">
                    ✅ No active alerts - everything looks good!
                </div>
            </section>
            """

        alert_html = "".join(
            [
                f"""<div class="alert alert-{a['level']}">
                <strong>[{a['source']}]</strong> {html.escape(a['message'])}
            </div>"""
                for a in alerts
            ]
        )

        return f"""
        <section class="dashboard-section" id="alerts">
            <h2>🔔 Alerts ({len(alerts)})</h2>
            {alert_html}
        </section>
        """

    def _render_trends(self) -> str:
        """Render trends section."""
        trends = []

        if self._sentiment_analyzer:
            sentiment_trend = self._sentiment_analyzer.get_sentiment_trend(
                days=self._config.days_lookback
            )
            if sentiment_trend:
                direction = (
                    "improving"
                    if sentiment_trend.improving
                    else "declining" if sentiment_trend.declining else "stable"
                )
                trends.append(
                    {
                        "metric": "Sentiment",
                        "direction": direction,
                        "change": sentiment_trend.change_percent,
                    }
                )

        if self._severity_analyzer:
            sev_trends = self._severity_analyzer.get_severity_trends(
                days=self._config.days_lookback
            )
            for trend in sev_trends:
                trends.append(
                    {
                        "metric": f"{trend.severity.value} Bugs",
                        "direction": trend.direction.value,
                        "change": trend.change_percent,
                    }
                )

        if not trends:
            return ""

        trend_items = "".join(
            [
                f"""<div class="trend-item trend-{t['direction']}">
                <span class="metric">{t['metric']}</span>
                <span class="direction">{t['direction'].title()}</span>
                <span class="change">{t['change']:+.1f}%</span>
            </div>"""
                for t in trends
            ]
        )

        return f"""
        <section class="dashboard-section" id="trends">
            <h2>📈 Trends ({self._config.days_lookback} days)</h2>
            <div class="trends-grid">
                {trend_items}
            </div>
        </section>
        """

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _stat_card(
        self,
        label: str,
        value: str,
        icon: str = "📊",
        color_class: str = "",
    ) -> str:
        """Generate a stat card HTML."""
        return f"""
        <div class="stat-card {color_class}">
            <span class="icon">{icon}</span>
            <span class="value">{value}</span>
            <span class="label">{label}</span>
        </div>
        """

    def _sentiment_color(self, percent: float) -> str:
        """Get color class for sentiment percentage."""
        if percent >= 60:
            return "success"
        elif percent >= 40:
            return "warning"
        else:
            return "danger"

    def _empty_section(self, title: str, message: str) -> str:
        """Generate an empty section placeholder."""
        return f"""
        <section class="dashboard-section empty">
            <h2>{title}</h2>
            <p class="empty-message">{message}</p>
        </section>
        """

    def _wrap_in_template(self, content: str) -> str:
        """Wrap content in HTML template."""
        theme_class = self._config.theme.value
        refresh_meta = ""
        if self._config.refresh_interval_seconds > 0:
            refresh_meta = f'<meta http-equiv="refresh" content="{self._config.refresh_interval_seconds}">'

        return f"""<!DOCTYPE html>
<html lang="en" class="theme-{theme_class}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    {refresh_meta}
    <title>{html.escape(self._config.title)}</title>
    <style>
        {self._get_styles()}
    </style>
</head>
<body>
    <header>
        <h1>{html.escape(self._config.title)}</h1>
    </header>
    <main>
        {content}
    </main>
    <footer>
        <p>Kaiju Guardians Feedback Dashboard • Generated by DashboardGenerator</p>
    </footer>
</body>
</html>"""

    def _get_styles(self) -> str:
        """Get CSS styles for the dashboard."""
        return """
        :root {
            --bg-primary: #f8fafc;
            --bg-secondary: #ffffff;
            --text-primary: #1e293b;
            --text-secondary: #64748b;
            --border-color: #e2e8f0;
            --accent-color: #3b82f6;
            --success-color: #22c55e;
            --warning-color: #f59e0b;
            --danger-color: #ef4444;
        }
        
        .theme-dark {
            --bg-primary: #0f172a;
            --bg-secondary: #1e293b;
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --border-color: #334155;
        }
        
        .theme-kaiju {
            --bg-primary: #1a1625;
            --bg-secondary: #2a2438;
            --text-primary: #e2e0e8;
            --text-secondary: #9990a8;
            --border-color: #3d3552;
            --accent-color: #9333ea;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
        }
        
        header {
            background: var(--bg-secondary);
            padding: 1.5rem 2rem;
            border-bottom: 1px solid var(--border-color);
        }
        
        header h1 {
            font-size: 1.5rem;
            font-weight: 600;
        }
        
        main {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }
        
        .dashboard-section {
            background: var(--bg-secondary);
            border-radius: 8px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            border: 1px solid var(--border-color);
        }
        
        .dashboard-section h2 {
            font-size: 1.25rem;
            margin-bottom: 1rem;
            color: var(--text-primary);
        }
        
        .dashboard-section h3 {
            font-size: 1rem;
            margin-bottom: 0.75rem;
            color: var(--text-secondary);
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
        }
        
        .stat-card {
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 1.5rem;
            background: var(--bg-primary);
            border-radius: 8px;
            text-align: center;
        }
        
        .stat-card .icon {
            font-size: 2rem;
            margin-bottom: 0.5rem;
        }
        
        .stat-card .value {
            font-size: 1.75rem;
            font-weight: 600;
        }
        
        .stat-card .label {
            font-size: 0.875rem;
            color: var(--text-secondary);
        }
        
        .stat-card.success { border-left: 4px solid var(--success-color); }
        .stat-card.warning { border-left: 4px solid var(--warning-color); }
        .stat-card.danger { border-left: 4px solid var(--danger-color); }
        
        .two-column {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 2rem;
        }
        
        .two-column .column.wide {
            grid-column: span 2;
        }
        
        @media (max-width: 768px) {
            .two-column {
                grid-template-columns: 1fr;
            }
            .two-column .column.wide {
                grid-column: span 1;
            }
        }
        
        .sentiment-bars, .severity-bars {
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }
        
        .sentiment-bar, .severity-bar {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }
        
        .sentiment-bar .label,
        .severity-bar .label {
            width: 120px;
            font-size: 0.875rem;
        }
        
        .sentiment-bar .bar,
        .severity-bar .bar {
            height: 24px;
            border-radius: 4px;
            min-width: 4px;
        }
        
        .sentiment-bar .value,
        .severity-bar .value {
            width: 50px;
            text-align: right;
            font-size: 0.875rem;
        }
        
        .feature-table {
            width: 100%;
            border-collapse: collapse;
        }
        
        .feature-table th,
        .feature-table td {
            padding: 0.75rem;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }
        
        .feature-table th {
            font-weight: 600;
            background: var(--bg-primary);
        }
        
        .feature-table .score {
            font-weight: 600;
            color: var(--accent-color);
        }
        
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 1rem;
            margin-bottom: 1.5rem;
        }
        
        .metric-card {
            display: flex;
            flex-direction: column;
            padding: 1rem;
            background: var(--bg-primary);
            border-radius: 8px;
            text-align: center;
        }
        
        .metric-card .icon {
            font-size: 1.5rem;
        }
        
        .metric-card .name {
            font-size: 0.75rem;
            color: var(--text-secondary);
        }
        
        .metric-card .value {
            font-size: 1.5rem;
            font-weight: 600;
        }
        
        .metric-card .trend {
            font-size: 0.875rem;
        }
        
        .alert {
            padding: 1rem;
            border-radius: 6px;
            margin-bottom: 0.5rem;
        }
        
        .alert-success {
            background: rgba(34, 197, 94, 0.1);
            border: 1px solid var(--success-color);
        }
        
        .alert-warning {
            background: rgba(245, 158, 11, 0.1);
            border: 1px solid var(--warning-color);
        }
        
        .alert-danger {
            background: rgba(239, 68, 68, 0.1);
            border: 1px solid var(--danger-color);
        }
        
        .trends-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
        }
        
        .trend-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.75rem 1rem;
            background: var(--bg-primary);
            border-radius: 6px;
        }
        
        .trend-improving { border-left: 3px solid var(--success-color); }
        .trend-stable { border-left: 3px solid var(--text-secondary); }
        .trend-degrading { border-left: 3px solid var(--danger-color); }
        
        ul {
            list-style: none;
        }
        
        ul li {
            padding: 0.5rem 0;
            border-bottom: 1px solid var(--border-color);
        }
        
        .empty-message {
            color: var(--text-secondary);
            font-style: italic;
        }
        
        .generated-time {
            font-size: 0.75rem;
            color: var(--text-secondary);
            margin-top: 1rem;
        }
        
        footer {
            text-align: center;
            padding: 2rem;
            color: var(--text-secondary);
            font-size: 0.875rem;
        }
        """


def generate_quick_report(
    sentiment_analyzer: Optional[SentimentAnalyzer] = None,
    severity_analyzer: Optional[SeverityAnalyzer] = None,
    feature_voting: Optional[FeatureVotingSystem] = None,
    ux_metrics: Optional[UXMetricsVisualizer] = None,
    output_path: Optional[Path | str] = None,
) -> str:
    """Quick helper to generate a dashboard with default settings."""
    config = DashboardConfig()
    generator = DashboardGenerator(config)

    if sentiment_analyzer:
        generator.set_sentiment_analyzer(sentiment_analyzer)
    if severity_analyzer:
        generator.set_severity_analyzer(severity_analyzer)
    if feature_voting:
        generator.set_feature_voting(feature_voting)
    if ux_metrics:
        generator.set_ux_metrics(ux_metrics)

    if output_path:
        return str(generator.generate_to_file(str(output_path)))

    return generator.generate()


__all__ = [
    "DashboardSection",
    "DashboardTheme",
    "DashboardConfig",
    "DashboardGenerator",
    "generate_quick_report",
    "MODULES_AVAILABLE",
]
