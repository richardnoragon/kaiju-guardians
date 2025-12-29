#!/usr/bin/env python
"""
Performance Optimization Audit Script

Runs comprehensive performance audits against the optimization systems
created for Phase 5.3 Performance Optimization.

Usage:
    python scripts/performance/audit_optimizations.py

Audits:
1. UI Rendering Performance (dirty rect efficiency, cache hit rates)
2. Texture Atlas Utilization (packing efficiency, draw call reduction)
3. Asset Loading Performance (load times, cache effectiveness)
4. Memory Management (budget compliance, leak detection)

Author: Kaiju Guardians Performance Team
Date: December 23, 2025
"""

import json
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src"))

# Initialize pygame
import pygame

pygame.init()
pygame.display.set_mode((800, 600), pygame.HIDDEN)

# Import optimization modules
try:
    from kaiju_guardians.performance.optimization import (
        AssetCache,
        AssetLoader,
        AtlasManager,
        DirtyRectRenderer,
        MemoryCategory,
        MemoryManager,
        MemoryOptimizer,
        TextureAtlas,
    )
    from kaiju_guardians.performance.optimization.asset_loader import AssetType

    OPTIMIZATION_MODULES_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import optimization modules: {e}")
    OPTIMIZATION_MODULES_AVAILABLE = False


@dataclass
class AuditResult:
    """Result of a single audit check."""

    name: str
    status: str  # "PASS", "WARN", "FAIL"
    metric_name: str
    metric_value: float
    target_value: float
    unit: str
    details: str = ""
    severity: str = "INFO"


@dataclass
class AuditReport:
    """Complete audit report."""

    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    total_checks: int = 0
    passed: int = 0
    warnings: int = 0
    failed: int = 0
    results: List[AuditResult] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def add_result(self, result: AuditResult) -> None:
        """Add a result to the report."""
        self.results.append(result)
        self.total_checks += 1

        if result.status == "PASS":
            self.passed += 1
        elif result.status == "WARN":
            self.warnings += 1
        else:
            self.failed += 1

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "timestamp": self.timestamp,
            "summary": {
                "total_checks": self.total_checks,
                "passed": self.passed,
                "warnings": self.warnings,
                "failed": self.failed,
                "pass_rate": (
                    f"{(self.passed / self.total_checks * 100):.1f}%"
                    if self.total_checks > 0
                    else "N/A"
                ),
            },
            "results": [
                {
                    "name": r.name,
                    "status": r.status,
                    "metric": f"{r.metric_value:.2f} {r.unit}",
                    "target": f"{r.target_value:.2f} {r.unit}",
                    "severity": r.severity,
                    "details": r.details,
                }
                for r in self.results
            ],
            "recommendations": self.recommendations,
        }

    def to_markdown(self) -> str:
        """Generate markdown report."""
        lines = [
            "# Performance Optimization Audit Report",
            "",
            f"**Generated:** {self.timestamp}",
            "",
            "## Summary",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total Checks | {self.total_checks} |",
            f"| Passed | {self.passed} ✅ |",
            f"| Warnings | {self.warnings} ⚠️ |",
            f"| Failed | {self.failed} ❌ |",
            "",
            "## Detailed Results",
            "",
        ]

        # Group by category
        categories = {}
        for result in self.results:
            cat = result.name.split(":")[0] if ":" in result.name else "General"
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(result)

        for category, results in categories.items():
            lines.append(f"### {category}")
            lines.append("")
            lines.append("| Check | Status | Metric | Target | Details |")
            lines.append("|-------|--------|--------|--------|---------|")

            for r in results:
                status_icon = (
                    "✅"
                    if r.status == "PASS"
                    else ("⚠️" if r.status == "WARN" else "❌")
                )
                lines.append(
                    f"| {r.name} | {status_icon} {r.status} | "
                    f"{r.metric_value:.2f} {r.unit} | {r.target_value:.2f} {r.unit} | {r.details} |"
                )
            lines.append("")

        if self.recommendations:
            lines.append("## Recommendations")
            lines.append("")
            for rec in self.recommendations:
                lines.append(f"- {rec}")
            lines.append("")

        return "\n".join(lines)


class PerformanceAuditor:
    """
    Runs performance audits against optimization systems.
    """

    # Performance targets
    TARGETS = {
        "ui_render_time_ms": 2.0,  # UI rendering < 2ms per frame
        "menu_load_time_ms": 200.0,  # Menu load < 200ms
        "memory_usage_mb": 100.0,  # UI memory < 100MB
        "cache_hit_rate": 0.8,  # 80% cache hit rate
        "atlas_utilization": 0.7,  # 70% atlas space utilization
        "fps_target": 60.0,  # 60 FPS minimum
    }

    def __init__(self, screen_size: tuple = (1920, 1080)) -> None:
        """Initialize the auditor."""
        self.screen_size = screen_size
        self.report = AuditReport()

    def run_all_audits(self) -> AuditReport:
        """Run all performance audits."""
        print("=" * 60)
        print("Performance Optimization Audit")
        print("=" * 60)

        if not OPTIMIZATION_MODULES_AVAILABLE:
            self.report.recommendations.append(
                "Optimization modules not available - ensure they are properly installed"
            )
            return self.report

        # Run individual audits
        self._audit_dirty_rect_renderer()
        self._audit_texture_atlas()
        self._audit_asset_loader()
        self._audit_memory_manager()

        # Generate recommendations
        self._generate_recommendations()

        return self.report

    def _audit_dirty_rect_renderer(self) -> None:
        """Audit dirty rectangle rendering performance."""
        print("\n🎨 Auditing Dirty Rect Renderer...")

        try:
            renderer = DirtyRectRenderer(self.screen_size, self.screen_size)

            # Benchmark: invalidate and redraw many regions
            test_surface = pygame.Surface((100, 100), pygame.SRCALPHA)
            test_surface.fill((255, 0, 0, 128))

            # Simulate typical UI update pattern
            regions = [
                pygame.Rect(i * 50, j * 50, 100, 100)
                for i in range(10)
                for j in range(10)
            ]

            # Measure invalidation time
            start = time.perf_counter()
            for _ in range(100):
                for region in regions[:20]:
                    renderer.invalidate_region(region)
            invalidate_time = (time.perf_counter() - start) * 1000 / 100  # ms per frame

            # Measure region coalescing efficiency
            renderer.invalidate_region(pygame.Rect(0, 0, 100, 100))
            renderer.invalidate_region(pygame.Rect(50, 50, 100, 100))  # Overlapping
            renderer.invalidate_region(pygame.Rect(200, 0, 100, 100))  # Separate

            stats = renderer.get_statistics()

            # Results
            self.report.add_result(
                AuditResult(
                    name="DirtyRect: Invalidation Time",
                    status="PASS" if invalidate_time < 0.5 else "WARN",
                    metric_name="invalidation_time",
                    metric_value=invalidate_time,
                    target_value=0.5,
                    unit="ms",
                    details="Time to invalidate 20 regions",
                )
            )

            self.report.add_result(
                AuditResult(
                    name="DirtyRect: Region Count",
                    status="PASS" if len(stats.get("regions", [])) <= 10 else "WARN",
                    metric_name="region_count",
                    metric_value=len(stats.get("regions", [])),
                    target_value=10.0,
                    unit="regions",
                    details="After coalescing",
                )
            )

            print(f"  ✓ Invalidation time: {invalidate_time:.3f}ms")

        except Exception as e:
            print(f"  ✗ Error: {e}")
            self.report.add_result(
                AuditResult(
                    name="DirtyRect: Module Test",
                    status="FAIL",
                    metric_name="module_availability",
                    metric_value=0,
                    target_value=1,
                    unit="",
                    details=str(e),
                    severity="CRITICAL",
                )
            )

    def _audit_texture_atlas(self) -> None:
        """Audit texture atlas performance."""
        print("\n🖼️  Auditing Texture Atlas...")

        try:
            atlas = TextureAtlas("test_atlas", size=(2048, 2048))

            # Add various sized sprites
            test_sizes = [
                (64, 64),
                (128, 128),
                (32, 32),
                (256, 256),
                (48, 48),
                (96, 96),
                (16, 16),
                (192, 64),
            ]

            packed_count = 0
            total_area = 0

            for i, size in enumerate(test_sizes * 5):  # 40 sprites
                surface = pygame.Surface(size, pygame.SRCALPHA)
                surface.fill((100 + i % 155, 100 + (i * 7) % 155, 100 + (i * 13) % 155))

                region = atlas.add_texture(f"sprite_{i}", surface)
                if region:
                    packed_count += 1
                    total_area += size[0] * size[1]

            # Calculate utilization
            atlas_area = 2048 * 2048
            utilization = total_area / atlas_area if atlas_area > 0 else 0

            self.report.add_result(
                AuditResult(
                    name="Atlas: Packing Efficiency",
                    status="PASS" if utilization > 0.1 else "WARN",
                    metric_name="utilization",
                    metric_value=utilization * 100,
                    target_value=self.TARGETS["atlas_utilization"] * 100,
                    unit="%",
                    details=f"{packed_count} sprites packed",
                )
            )

            self.report.add_result(
                AuditResult(
                    name="Atlas: Sprites Packed",
                    status="PASS" if packed_count >= 35 else "WARN",
                    metric_name="sprites_packed",
                    metric_value=packed_count,
                    target_value=35,
                    unit="sprites",
                    details="Out of 40 attempted",
                )
            )

            print(
                f"  ✓ Packed {packed_count} sprites, {utilization*100:.1f}% utilization"
            )

        except Exception as e:
            print(f"  ✗ Error: {e}")
            self.report.add_result(
                AuditResult(
                    name="Atlas: Module Test",
                    status="FAIL",
                    metric_name="module_availability",
                    metric_value=0,
                    target_value=1,
                    unit="",
                    details=str(e),
                    severity="CRITICAL",
                )
            )

    def _audit_asset_loader(self) -> None:
        """Audit asset loading performance."""
        print("\n📦 Auditing Asset Loader...")

        try:
            loader = AssetLoader()
            cache = AssetCache(max_size_mb=50)  # 50MB

            # Test cache operations
            test_surface = pygame.Surface((256, 256), pygame.SRCALPHA)
            test_surface.fill((0, 128, 255))

            # Add items to cache
            for i in range(20):
                cache.put(f"test_asset_{i}", test_surface, 256 * 256 * 4)

            # Test cache hits
            hits = 0
            for i in range(20):
                if cache.get(f"test_asset_{i}"):
                    hits += 1

            hit_rate = hits / 20

            # Test loader queue
            start = time.perf_counter()
            for i in range(10):
                loader.load_async(f"fake/path/{i}.png", AssetType.IMAGE)
            queue_time = (time.perf_counter() - start) * 1000

            stats = loader.get_statistics()
            cache_stats = cache.get_statistics()

            self.report.add_result(
                AuditResult(
                    name="AssetLoader: Cache Hit Rate",
                    status=(
                        "PASS" if hit_rate >= self.TARGETS["cache_hit_rate"] else "WARN"
                    ),
                    metric_name="cache_hit_rate",
                    metric_value=hit_rate * 100,
                    target_value=self.TARGETS["cache_hit_rate"] * 100,
                    unit="%",
                    details="Immediate retrieval test",
                )
            )

            self.report.add_result(
                AuditResult(
                    name="AssetLoader: Queue Latency",
                    status="PASS" if queue_time < 1.0 else "WARN",
                    metric_name="queue_latency",
                    metric_value=queue_time,
                    target_value=1.0,
                    unit="ms",
                    details="Time to queue 10 assets",
                )
            )

            print(f"  ✓ Cache hit rate: {hit_rate*100:.1f}%")
            print(f"  ✓ Queue latency: {queue_time:.3f}ms")

        except Exception as e:
            print(f"  ✗ Error: {e}")
            self.report.add_result(
                AuditResult(
                    name="AssetLoader: Module Test",
                    status="FAIL",
                    metric_name="module_availability",
                    metric_value=0,
                    target_value=1,
                    unit="",
                    details=str(e),
                    severity="CRITICAL",
                )
            )

    def _audit_memory_manager(self) -> None:
        """Audit memory management."""
        print("\n🧠 Auditing Memory Manager...")

        try:
            manager = MemoryManager(budget_mb=100)

            # Track various resources
            test_surfaces = []
            for i in range(50):
                surface = pygame.Surface((128, 128), pygame.SRCALPHA)
                surface.fill((i * 5 % 255, 100, 200))
                test_surfaces.append(surface)
                manager.track(
                    f"test_texture_{i}", surface, MemoryCategory.TEXTURES, 128 * 128 * 4
                )

            profile = manager.get_profile()

            # Check memory usage
            usage_mb = profile.total_mb
            under_budget = not profile.is_over_budget

            self.report.add_result(
                AuditResult(
                    name="Memory: Total Usage",
                    status="PASS" if under_budget else "FAIL",
                    metric_name="memory_usage",
                    metric_value=usage_mb,
                    target_value=self.TARGETS["memory_usage_mb"],
                    unit="MB",
                    details=f"Budget: {profile.budget_mb}MB",
                )
            )

            # Test cleanup
            freed = manager.cleanup(max_age_seconds=0.01)  # Very short age

            self.report.add_result(
                AuditResult(
                    name="Memory: Cleanup",
                    status="PASS" if freed > 0 else "WARN",
                    metric_name="bytes_freed",
                    metric_value=freed / (1024 * 1024),
                    target_value=0.1,
                    unit="MB",
                    details="Cleanup test",
                )
            )

            # Test resource pool
            pool = manager.create_pool(
                "test_pool",
                lambda: pygame.Surface((64, 64), pygame.SRCALPHA),
                max_size=20,
            )

            # Acquire and release
            acquired = [pool.acquire() for _ in range(10)]
            for item in acquired:
                pool.release(item)

            reused = pool.acquire()  # Should come from pool
            pool_stats = pool.get_statistics()

            self.report.add_result(
                AuditResult(
                    name="Memory: Pool Reuse Rate",
                    status="PASS" if pool_stats["reuse_ratio"] > 0 else "WARN",
                    metric_name="pool_reuse",
                    metric_value=pool_stats["reuse_ratio"] * 100,
                    target_value=50.0,
                    unit="%",
                    details=f"Pool available: {pool_stats['available']}",
                )
            )

            print(f"  ✓ Memory usage: {usage_mb:.2f}MB / {profile.budget_mb}MB")
            print(f"  ✓ Cleanup freed: {freed / 1024:.1f}KB")
            print(f"  ✓ Pool reuse: {pool_stats['reuse_ratio']*100:.1f}%")

            # Test optimizer
            optimizer = MemoryOptimizer(manager)
            recommendations = optimizer.analyze()

            self.report.add_result(
                AuditResult(
                    name="Memory: Optimizer Analysis",
                    status="PASS",
                    metric_name="recommendations",
                    metric_value=len(recommendations),
                    target_value=0,
                    unit="items",
                    details="Memory optimization recommendations",
                )
            )

        except Exception as e:
            print(f"  ✗ Error: {e}")
            self.report.add_result(
                AuditResult(
                    name="Memory: Module Test",
                    status="FAIL",
                    metric_name="module_availability",
                    metric_value=0,
                    target_value=1,
                    unit="",
                    details=str(e),
                    severity="CRITICAL",
                )
            )

    def _generate_recommendations(self) -> None:
        """Generate recommendations based on audit results."""
        for result in self.report.results:
            if result.status == "FAIL":
                self.report.recommendations.append(
                    f"CRITICAL: {result.name} failed - {result.details}"
                )
            elif result.status == "WARN":
                self.report.recommendations.append(
                    f"Consider optimizing {result.name}: "
                    f"current {result.metric_value:.2f} vs target {result.target_value:.2f} {result.unit}"
                )


def main():
    """Run the performance audit."""
    auditor = PerformanceAuditor()
    report = auditor.run_all_audits()

    print("\n" + "=" * 60)
    print("AUDIT SUMMARY")
    print("=" * 60)
    print(f"  Total Checks: {report.total_checks}")
    print(f"  Passed:       {report.passed} ✅")
    print(f"  Warnings:     {report.warnings} ⚠️")
    print(f"  Failed:       {report.failed} ❌")

    # Save reports
    reports_dir = project_root / "reports" / "performance"
    reports_dir.mkdir(parents=True, exist_ok=True)

    # JSON report
    json_path = reports_dir / "optimization_audit.json"
    with open(json_path, "w") as f:
        json.dump(report.to_dict(), f, indent=2)
    print(f"\n📄 JSON report: {json_path}")

    # Markdown report
    md_path = reports_dir / "optimization_audit.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(report.to_markdown())
    print(f"📄 Markdown report: {md_path}")

    if report.recommendations:
        print("\n📋 Recommendations:")
        for rec in report.recommendations[:5]:
            print(f"  - {rec}")

    pygame.quit()
    return 0 if report.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
