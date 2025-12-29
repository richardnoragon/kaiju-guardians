"""
Feedback Analysis Dashboard

A comprehensive dashboard for analyzing beta tester feedback,
including sentiment analysis, bug severity distribution,
feature request voting, and UX metric visualization.

Phase 4.3 - Feedback Collection Systems
"""

from .dashboard_generator import DashboardConfig, DashboardGenerator
from .feature_voting import FeatureRequest, FeatureVotingSystem, VoteType
from .sentiment_analyzer import SentimentAnalyzer, SentimentCategory, SentimentResult
from .severity_analyzer import SeverityAnalyzer, SeverityDistribution
from .ux_metrics import MetricTrend, UXMetric, UXMetricsVisualizer

__all__ = [
    # Sentiment Analysis
    "SentimentAnalyzer",
    "SentimentResult",
    "SentimentCategory",
    # Severity Analysis
    "SeverityAnalyzer",
    "SeverityDistribution",
    # Feature Voting
    "FeatureVotingSystem",
    "FeatureRequest",
    "VoteType",
    # UX Metrics
    "UXMetricsVisualizer",
    "UXMetric",
    "MetricTrend",
    # Dashboard
    "DashboardGenerator",
    "DashboardConfig",
]
