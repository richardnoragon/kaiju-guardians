"""
UX Metrics Visualizer - UX Metric Visualization

Visualizes UX metrics for the feedback analysis dashboard.
Generates charts and reports using Plotly for interactive visualization.

Features:
- Session duration analysis
- Feature usage heatmaps
- Error rate tracking
- User journey visualization
- Trend analysis
- Export to HTML/PNG
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LOGGER = logging.getLogger(__name__)

# Optional Plotly import - graceful fallback
try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    LOGGER.warning("Plotly not available - charts will be disabled")


class MetricType(str, Enum):
    """Types of UX metrics."""

    SESSION_DURATION = "session_duration"
    FEATURE_USAGE = "feature_usage"
    ERROR_RATE = "error_rate"
    LOAD_TIME = "load_time"
    FPS = "fps"
    INPUT_LATENCY = "input_latency"
    COMPLETION_RATE = "completion_rate"
    RETRY_RATE = "retry_rate"
    MENU_TIME = "menu_time"
    TUTORIAL_PROGRESS = "tutorial_progress"


class MetricTrend(str, Enum):
    """Trend direction for metrics."""

    IMPROVING = "improving"
    STABLE = "stable"
    DEGRADING = "degrading"


class TimeGranularity(str, Enum):
    """Time granularity for aggregation."""

    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


@dataclass(slots=True)
class UXMetric:
    """A single UX metric data point."""

    metric_id: str
    metric_type: MetricType
    value: float
    timestamp: datetime
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    game_version: Optional[str] = None
    platform: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "metric_id": self.metric_id,
            "metric_type": self.metric_type.value,
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
            "session_id": self.session_id,
            "user_id": self.user_id,
            "game_version": self.game_version,
            "platform": self.platform,
            "context": self.context,
        }


@dataclass(slots=True)
class MetricSummary:
    """Summary statistics for a metric."""

    metric_type: MetricType
    count: int
    min_value: float
    max_value: float
    mean_value: float
    median_value: float
    std_dev: float
    percentile_25: float
    percentile_75: float
    percentile_95: float
    trend: MetricTrend
    trend_change_percent: float


@dataclass(slots=True)
class FeatureUsageData:
    """Feature usage statistics."""

    feature_name: str
    usage_count: int
    unique_users: int
    average_duration_seconds: float
    completion_rate: float
    error_rate: float


class UXMetricsVisualizer:
    """
    Visualizes UX metrics for the feedback analysis dashboard.

    Features:
    - Collect and store metrics
    - Calculate statistics
    - Generate visualizations
    - Trend analysis
    - Export reports
    """

    def __init__(
        self,
        storage_path: Optional[Path | str] = None,
    ) -> None:
        self._storage_path = Path(storage_path) if storage_path else None
        self._metrics: List[UXMetric] = []
        self._feature_usage: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        if self._storage_path:
            self._storage_path.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Data Collection
    # ------------------------------------------------------------------

    def add_metric(self, metric: UXMetric) -> None:
        """Add a UX metric data point."""
        self._metrics.append(metric)

    def add_metrics(self, metrics: List[UXMetric]) -> None:
        """Add multiple metrics."""
        self._metrics.extend(metrics)

    def record_feature_usage(
        self,
        feature_name: str,
        user_id: str,
        duration_seconds: float,
        completed: bool,
        had_error: bool,
    ) -> None:
        """Record a feature usage event."""
        self._feature_usage[feature_name].append(
            {
                "user_id": user_id,
                "duration_seconds": duration_seconds,
                "completed": completed,
                "had_error": had_error,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    def clear_metrics(self) -> None:
        """Clear all stored metrics."""
        self._metrics.clear()
        self._feature_usage.clear()

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_metric_summary(
        self,
        metric_type: MetricType,
        days: int = 7,
    ) -> Optional[MetricSummary]:
        """Get summary statistics for a metric type."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        values = [
            m.value
            for m in self._metrics
            if m.metric_type == metric_type and m.timestamp >= cutoff
        ]

        if not values:
            return None

        values_sorted = sorted(values)
        n = len(values)

        mean = sum(values) / n
        variance = sum((x - mean) ** 2 for x in values) / n
        std_dev = variance**0.5

        def percentile(pct: float) -> float:
            idx = int(n * pct / 100)
            return values_sorted[min(idx, n - 1)]

        # Calculate trend
        trend, trend_change = self._calculate_trend(metric_type, days)

        return MetricSummary(
            metric_type=metric_type,
            count=n,
            min_value=min(values),
            max_value=max(values),
            mean_value=mean,
            median_value=percentile(50),
            std_dev=std_dev,
            percentile_25=percentile(25),
            percentile_75=percentile(75),
            percentile_95=percentile(95),
            trend=trend,
            trend_change_percent=trend_change,
        )

    def _calculate_trend(
        self,
        metric_type: MetricType,
        days: int,
    ) -> Tuple[MetricTrend, float]:
        """Calculate trend for a metric."""
        now = datetime.now(timezone.utc)
        midpoint = now - timedelta(days=days // 2)
        cutoff = now - timedelta(days=days)

        recent = [
            m.value
            for m in self._metrics
            if m.metric_type == metric_type and m.timestamp >= midpoint
        ]
        older = [
            m.value
            for m in self._metrics
            if m.metric_type == metric_type and cutoff <= m.timestamp < midpoint
        ]

        if not recent or not older:
            return MetricTrend.STABLE, 0.0

        recent_mean = sum(recent) / len(recent)
        older_mean = sum(older) / len(older)

        if older_mean == 0:
            return MetricTrend.STABLE, 0.0

        change = ((recent_mean - older_mean) / older_mean) * 100

        # Determine trend (depends on metric - some higher is better, some lower)
        improving_when_higher = {
            MetricType.FPS,
            MetricType.COMPLETION_RATE,
            MetricType.TUTORIAL_PROGRESS,
        }

        if metric_type in improving_when_higher:
            if change > 5:
                trend = MetricTrend.IMPROVING
            elif change < -5:
                trend = MetricTrend.DEGRADING
            else:
                trend = MetricTrend.STABLE
        else:  # Lower is better (errors, latency, etc.)
            if change < -5:
                trend = MetricTrend.IMPROVING
            elif change > 5:
                trend = MetricTrend.DEGRADING
            else:
                trend = MetricTrend.STABLE

        return trend, round(change, 1)

    def get_feature_usage_stats(self) -> List[FeatureUsageData]:
        """Get usage statistics for all features."""
        stats = []

        for feature_name, usages in self._feature_usage.items():
            if not usages:
                continue

            unique_users = len(set(u["user_id"] for u in usages))
            durations = [u["duration_seconds"] for u in usages]
            completed = sum(1 for u in usages if u["completed"])
            errors = sum(1 for u in usages if u["had_error"])

            stats.append(
                FeatureUsageData(
                    feature_name=feature_name,
                    usage_count=len(usages),
                    unique_users=unique_users,
                    average_duration_seconds=sum(durations) / len(durations),
                    completion_rate=completed / len(usages) if usages else 0,
                    error_rate=errors / len(usages) if usages else 0,
                )
            )

        stats.sort(key=lambda s: s.usage_count, reverse=True)
        return stats

    # ------------------------------------------------------------------
    # Aggregation
    # ------------------------------------------------------------------

    def aggregate_metrics(
        self,
        metric_type: MetricType,
        granularity: TimeGranularity,
        days: int = 30,
    ) -> List[Dict[str, Any]]:
        """Aggregate metrics by time period."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        filtered = [
            m
            for m in self._metrics
            if m.metric_type == metric_type and m.timestamp >= cutoff
        ]

        # Group by period
        buckets: Dict[str, List[float]] = defaultdict(list)

        for metric in filtered:
            if granularity == TimeGranularity.HOURLY:
                key = metric.timestamp.strftime("%Y-%m-%d %H:00")
            elif granularity == TimeGranularity.DAILY:
                key = metric.timestamp.strftime("%Y-%m-%d")
            elif granularity == TimeGranularity.WEEKLY:
                # Week number
                key = metric.timestamp.strftime("%Y-W%W")
            else:  # Monthly
                key = metric.timestamp.strftime("%Y-%m")

            buckets[key].append(metric.value)

        # Calculate aggregates
        results = []
        for period, values in sorted(buckets.items()):
            results.append(
                {
                    "period": period,
                    "count": len(values),
                    "mean": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                }
            )

        return results

    # ------------------------------------------------------------------
    # Visualization
    # ------------------------------------------------------------------

    def create_session_duration_chart(
        self,
        days: int = 7,
    ) -> Optional[Any]:
        """Create session duration distribution chart."""
        if not PLOTLY_AVAILABLE:
            LOGGER.warning("Plotly not available")
            return None

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        values = [
            m.value
            for m in self._metrics
            if m.metric_type == MetricType.SESSION_DURATION and m.timestamp >= cutoff
        ]

        if not values:
            return None

        fig = go.Figure()

        fig.add_trace(
            go.Histogram(
                x=values,
                nbinsx=20,
                name="Session Duration",
                marker_color="rgb(55, 83, 109)",
            )
        )

        fig.update_layout(
            title="Session Duration Distribution",
            xaxis_title="Duration (minutes)",
            yaxis_title="Count",
            template="plotly_white",
        )

        return fig

    def create_error_rate_timeline(
        self,
        days: int = 14,
    ) -> Optional[Any]:
        """Create error rate over time chart."""
        if not PLOTLY_AVAILABLE:
            return None

        data = self.aggregate_metrics(
            MetricType.ERROR_RATE,
            TimeGranularity.DAILY,
            days=days,
        )

        if not data:
            return None

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=[d["period"] for d in data],
                y=[d["mean"] * 100 for d in data],  # As percentage
                mode="lines+markers",
                name="Error Rate",
                line=dict(color="rgb(219, 64, 82)"),
            )
        )

        fig.update_layout(
            title="Error Rate Over Time",
            xaxis_title="Date",
            yaxis_title="Error Rate (%)",
            template="plotly_white",
        )

        return fig

    def create_feature_usage_heatmap(self) -> Optional[Any]:
        """Create feature usage heatmap."""
        if not PLOTLY_AVAILABLE:
            return None

        stats = self.get_feature_usage_stats()
        if not stats:
            return None

        features = [s.feature_name for s in stats[:15]]  # Top 15
        metrics = ["Usage Count", "Unique Users", "Completion %", "Avg Duration"]

        values = []
        for stat in stats[:15]:
            values.append(
                [
                    stat.usage_count,
                    stat.unique_users,
                    stat.completion_rate * 100,
                    stat.average_duration_seconds,
                ]
            )

        # Normalize for heatmap
        z_normalized = []
        for row in values:
            normalized_row = []
            for i, val in enumerate(row):
                col_vals = [v[i] for v in values]
                max_val = max(col_vals) if col_vals else 1
                normalized_row.append(val / max_val if max_val > 0 else 0)
            z_normalized.append(normalized_row)

        fig = go.Figure(
            data=go.Heatmap(
                z=z_normalized,
                x=metrics,
                y=features,
                colorscale="Blues",
                text=[[f"{v:.1f}" for v in row] for row in values],
                texttemplate="%{text}",
                textfont={"size": 10},
            )
        )

        fig.update_layout(
            title="Feature Usage Heatmap",
            template="plotly_white",
        )

        return fig

    def create_fps_performance_chart(
        self,
        days: int = 7,
    ) -> Optional[Any]:
        """Create FPS performance chart."""
        if not PLOTLY_AVAILABLE:
            return None

        data = self.aggregate_metrics(
            MetricType.FPS,
            TimeGranularity.DAILY,
            days=days,
        )

        if not data:
            return None

        fig = go.Figure()

        periods = [d["period"] for d in data]
        means = [d["mean"] for d in data]
        mins = [d["min"] for d in data]
        maxs = [d["max"] for d in data]

        # Range area
        fig.add_trace(
            go.Scatter(
                x=periods + periods[::-1],
                y=maxs + mins[::-1],
                fill="toself",
                fillcolor="rgba(55, 83, 109, 0.2)",
                line=dict(color="rgba(255,255,255,0)"),
                name="Min-Max Range",
            )
        )

        # Mean line
        fig.add_trace(
            go.Scatter(
                x=periods,
                y=means,
                mode="lines+markers",
                name="Average FPS",
                line=dict(color="rgb(55, 83, 109)"),
            )
        )

        # Target line
        fig.add_hline(
            y=60,
            line_dash="dash",
            line_color="green",
            annotation_text="Target: 60 FPS",
        )

        fig.update_layout(
            title="FPS Performance Over Time",
            xaxis_title="Date",
            yaxis_title="FPS",
            template="plotly_white",
        )

        return fig

    def create_dashboard_overview(
        self,
        days: int = 7,
    ) -> Optional[Any]:
        """Create a dashboard overview with multiple charts."""
        if not PLOTLY_AVAILABLE:
            return None

        fig = make_subplots(
            rows=2,
            cols=2,
            subplot_titles=(
                "Session Duration",
                "Error Rate",
                "FPS Performance",
                "Feature Usage",
            ),
            specs=[
                [{"type": "histogram"}, {"type": "scatter"}],
                [{"type": "scatter"}, {"type": "bar"}],
            ],
        )

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        # 1. Session Duration Histogram
        session_values = [
            m.value
            for m in self._metrics
            if m.metric_type == MetricType.SESSION_DURATION and m.timestamp >= cutoff
        ]
        if session_values:
            fig.add_trace(
                go.Histogram(x=session_values, name="Sessions"),
                row=1,
                col=1,
            )

        # 2. Error Rate Timeline
        error_data = self.aggregate_metrics(
            MetricType.ERROR_RATE, TimeGranularity.DAILY, days
        )
        if error_data:
            fig.add_trace(
                go.Scatter(
                    x=[d["period"] for d in error_data],
                    y=[d["mean"] * 100 for d in error_data],
                    mode="lines+markers",
                    name="Error Rate",
                ),
                row=1,
                col=2,
            )

        # 3. FPS Timeline
        fps_data = self.aggregate_metrics(MetricType.FPS, TimeGranularity.DAILY, days)
        if fps_data:
            fig.add_trace(
                go.Scatter(
                    x=[d["period"] for d in fps_data],
                    y=[d["mean"] for d in fps_data],
                    mode="lines+markers",
                    name="FPS",
                ),
                row=2,
                col=1,
            )

        # 4. Feature Usage Bar
        feature_stats = self.get_feature_usage_stats()[:10]
        if feature_stats:
            fig.add_trace(
                go.Bar(
                    x=[s.feature_name for s in feature_stats],
                    y=[s.usage_count for s in feature_stats],
                    name="Usage",
                ),
                row=2,
                col=2,
            )

        fig.update_layout(
            height=700,
            title_text="UX Metrics Dashboard",
            template="plotly_white",
            showlegend=False,
        )

        return fig

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_chart_to_html(
        self,
        chart: Any,
        output_path: Path | str,
    ) -> bool:
        """Export a chart to HTML file."""
        if not PLOTLY_AVAILABLE:
            return False

        try:
            chart.write_html(str(output_path))
            return True
        except Exception as e:
            LOGGER.error("Failed to export chart: %s", e)
            return False

    def export_chart_to_png(
        self,
        chart: Any,
        output_path: Path | str,
    ) -> bool:
        """Export a chart to PNG file (requires kaleido)."""
        if not PLOTLY_AVAILABLE:
            return False

        try:
            chart.write_image(str(output_path))
            return True
        except Exception as e:
            LOGGER.error("Failed to export chart to PNG: %s", e)
            return False

    def export_metrics_report(self) -> Dict[str, Any]:
        """Export a complete metrics report."""
        summaries = {}
        for metric_type in MetricType:
            summary = self.get_metric_summary(metric_type)
            if summary:
                summaries[metric_type.value] = {
                    "count": summary.count,
                    "mean": round(summary.mean_value, 2),
                    "median": round(summary.median_value, 2),
                    "min": round(summary.min_value, 2),
                    "max": round(summary.max_value, 2),
                    "std_dev": round(summary.std_dev, 2),
                    "trend": summary.trend.value,
                    "trend_change": summary.trend_change_percent,
                }

        feature_stats = self.get_feature_usage_stats()

        return {
            "report_date": datetime.now(timezone.utc).isoformat(),
            "total_metrics": len(self._metrics),
            "metric_summaries": summaries,
            "feature_usage": [
                {
                    "feature": s.feature_name,
                    "usage_count": s.usage_count,
                    "unique_users": s.unique_users,
                    "completion_rate": round(s.completion_rate * 100, 1),
                    "error_rate": round(s.error_rate * 100, 1),
                }
                for s in feature_stats
            ],
            "alerts": self._generate_alerts(),
        }

    def _generate_alerts(self) -> List[Dict[str, Any]]:
        """Generate alerts based on metrics."""
        alerts = []

        # Check FPS
        fps_summary = self.get_metric_summary(MetricType.FPS)
        if fps_summary and fps_summary.percentile_25 < 30:
            alerts.append(
                {
                    "level": "warning",
                    "metric": "FPS",
                    "message": f"25% of sessions have FPS below 30 (actual: {fps_summary.percentile_25:.0f})",
                }
            )

        # Check error rate
        error_summary = self.get_metric_summary(MetricType.ERROR_RATE)
        if error_summary and error_summary.mean_value > 0.05:
            alerts.append(
                {
                    "level": "warning",
                    "metric": "Error Rate",
                    "message": f"Error rate above 5% (actual: {error_summary.mean_value * 100:.1f}%)",
                }
            )

        # Check degrading trends
        for metric_type in MetricType:
            summary = self.get_metric_summary(metric_type)
            if summary and summary.trend == MetricTrend.DEGRADING:
                if abs(summary.trend_change_percent) > 20:
                    alerts.append(
                        {
                            "level": "alert",
                            "metric": metric_type.value,
                            "message": f"{metric_type.value} degrading by {abs(summary.trend_change_percent):.1f}%",
                        }
                    )

        return alerts


__all__ = [
    "MetricType",
    "MetricTrend",
    "TimeGranularity",
    "UXMetric",
    "MetricSummary",
    "FeatureUsageData",
    "UXMetricsVisualizer",
    "PLOTLY_AVAILABLE",
]
