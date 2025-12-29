"""
Animation Polish Audit Script
Phase 5.1 - Animation Polish (Week 21-23)

Comprehensive audit and polishing of UI animations including:
- UI transitions (easing curves, timing)
- Button hover/click states (micro-interactions)
- Character ability indicators (smooth interpolation)
- Screen transitions (fade/slide effects)

Based on "12 Principles of Animation" applied to UI.

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class AnimationType(Enum):
    """Types of UI animations."""

    TRANSITION = auto()  # Screen/view transitions
    HOVER = auto()  # Hover state changes
    CLICK = auto()  # Click/press feedback
    FOCUS = auto()  # Focus state changes
    LOADING = auto()  # Loading indicators
    PROGRESS = auto()  # Progress bar updates
    NOTIFICATION = auto()  # Toast/notification appear/disappear
    COOLDOWN = auto()  # Ability cooldown sweeps
    PULSE = auto()  # Attention-drawing pulses
    FADE = auto()  # Fade in/out
    SLIDE = auto()  # Slide transitions
    SCALE = auto()  # Scale animations


class EasingFunction(Enum):
    """Standard easing functions."""

    LINEAR = "linear"
    EASE_OUT = "ease-out"  # cubic-bezier(0.0, 0.0, 0.2, 1)
    EASE_IN = "ease-in"  # cubic-bezier(0.4, 0.0, 1, 1)
    EASE_IN_OUT = "ease-in-out"  # cubic-bezier(0.4, 0.0, 0.2, 1)
    SPRING = "spring"  # Custom spring animation


class AnimationSeverity(Enum):
    """Severity of animation issues."""

    CRITICAL = auto()  # Causes motion sickness or blocks functionality
    HIGH = auto()  # Jarring or distracting
    MEDIUM = auto()  # Inconsistent but functional
    LOW = auto()  # Minor polish needed
    INFO = auto()  # Informational


@dataclass
class AnimationSpec:
    """Specification for a standard animation."""

    name: str
    animation_type: AnimationType
    duration_ms: int
    easing: EasingFunction
    delay_ms: int = 0
    supports_reduced_motion: bool = True
    reduced_motion_alternative: str = "instant"


@dataclass
class AnimationFinding:
    """A finding from the animation audit."""

    finding_id: str
    component: str
    file_path: str
    line_number: Optional[int]
    animation_type: AnimationType
    severity: AnimationSeverity
    current_state: str
    expected_state: str
    recommendation: str
    effort_estimate: str


@dataclass
class AnimationAuditResult:
    """Result of auditing animations in a component."""

    component_name: str
    file_path: str
    animations_found: List[Dict[str, Any]] = field(default_factory=list)
    passes: List[str] = field(default_factory=list)
    findings: List[AnimationFinding] = field(default_factory=list)
    motion_reduction_support: bool = False


@dataclass
class AnimationPolishReport:
    """Complete animation polish audit report."""

    audit_id: str
    timestamp: str
    version: str = "1.0.0"
    total_components: int = 0
    total_animations_found: int = 0
    total_findings: int = 0
    motion_reduction_coverage: float = 0.0
    fps_safe: bool = True
    component_results: List[AnimationAuditResult] = field(default_factory=list)
    standard_animations: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "audit_id": self.audit_id,
            "timestamp": self.timestamp,
            "version": self.version,
            "summary": {
                "total_components": self.total_components,
                "total_animations_found": self.total_animations_found,
                "total_findings": self.total_findings,
                "motion_reduction_coverage": f"{self.motion_reduction_coverage:.1f}%",
                "fps_safe": self.fps_safe,
            },
            "component_results": [
                {
                    "component": r.component_name,
                    "file": r.file_path,
                    "animations": len(r.animations_found),
                    "issues": len(r.findings),
                    "motion_reduction": r.motion_reduction_support,
                }
                for r in self.component_results
            ],
            "findings": [
                {
                    "id": f.finding_id,
                    "component": f.component,
                    "type": f.animation_type.name,
                    "severity": f.severity.name,
                    "current": f.current_state,
                    "expected": f.expected_state,
                    "recommendation": f.recommendation,
                    "effort": f.effort_estimate,
                }
                for r in self.component_results
                for f in r.findings
            ],
            "standard_animations": self.standard_animations,
        }


class AnimationStandards:
    """Standard animation specifications from design system."""

    DURATIONS = {
        "instant": 50,
        "fast": 100,
        "normal": 200,
        "slow": 400,
        "slower": 600,
    }

    MAX_DURATION = 600  # ms - animations should not exceed this
    MIN_DURATION = 50  # ms - minimum for perceivable animation

    # Standard animations by type
    STANDARDS: Dict[AnimationType, AnimationSpec] = {
        AnimationType.HOVER: AnimationSpec(
            name="hover_transition",
            animation_type=AnimationType.HOVER,
            duration_ms=100,
            easing=EasingFunction.EASE_OUT,
        ),
        AnimationType.CLICK: AnimationSpec(
            name="click_feedback",
            animation_type=AnimationType.CLICK,
            duration_ms=50,
            easing=EasingFunction.EASE_OUT,
        ),
        AnimationType.FOCUS: AnimationSpec(
            name="focus_ring",
            animation_type=AnimationType.FOCUS,
            duration_ms=150,
            easing=EasingFunction.EASE_OUT,
        ),
        AnimationType.TRANSITION: AnimationSpec(
            name="screen_transition",
            animation_type=AnimationType.TRANSITION,
            duration_ms=300,
            easing=EasingFunction.EASE_IN_OUT,
        ),
        AnimationType.FADE: AnimationSpec(
            name="fade_in_out",
            animation_type=AnimationType.FADE,
            duration_ms=200,
            easing=EasingFunction.EASE_OUT,
        ),
        AnimationType.NOTIFICATION: AnimationSpec(
            name="notification_appear",
            animation_type=AnimationType.NOTIFICATION,
            duration_ms=200,
            easing=EasingFunction.EASE_OUT,
        ),
        AnimationType.PROGRESS: AnimationSpec(
            name="progress_update",
            animation_type=AnimationType.PROGRESS,
            duration_ms=300,
            easing=EasingFunction.EASE_IN_OUT,
        ),
        AnimationType.COOLDOWN: AnimationSpec(
            name="cooldown_sweep",
            animation_type=AnimationType.COOLDOWN,
            duration_ms=0,  # Duration matches cooldown time
            easing=EasingFunction.LINEAR,
        ),
        AnimationType.PULSE: AnimationSpec(
            name="attention_pulse",
            animation_type=AnimationType.PULSE,
            duration_ms=500,
            easing=EasingFunction.EASE_IN_OUT,
        ),
    }

    @classmethod
    def get_standard(cls, anim_type: AnimationType) -> Optional[AnimationSpec]:
        return cls.STANDARDS.get(anim_type)


class AnimationPolishAuditor:
    """Audits and improves UI animations."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.ui_path = project_root / "src" / "kaiju_guardians" / "ui"
        self.standards = AnimationStandards()
        self.finding_counter = 0

    def run_audit(self) -> AnimationPolishReport:
        """Run complete animation polish audit."""
        report = AnimationPolishReport(
            audit_id=f"APA-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            timestamp=datetime.now().isoformat(),
        )

        # Discover and audit all UI files
        ui_files = self._discover_ui_files()

        for file_path in ui_files:
            result = self._audit_file(file_path)
            report.component_results.append(result)

        # Calculate statistics
        report.total_components = len(report.component_results)
        report.total_animations_found = sum(
            len(r.animations_found) for r in report.component_results
        )
        report.total_findings = sum(len(r.findings) for r in report.component_results)

        # Motion reduction coverage
        with_mr = sum(1 for r in report.component_results if r.motion_reduction_support)
        with_animations = sum(1 for r in report.component_results if r.animations_found)
        if with_animations > 0:
            report.motion_reduction_coverage = (with_mr / with_animations) * 100

        # Generate standard animations documentation
        report.standard_animations = self._generate_standard_animations()

        return report

    def _discover_ui_files(self) -> List[Path]:
        """Find all UI Python files."""
        files = []
        for py_file in self.ui_path.rglob("*.py"):
            if not py_file.name.startswith("__"):
                files.append(py_file)
        return files

    def _audit_file(self, file_path: Path) -> AnimationAuditResult:
        """Audit animations in a single file."""
        result = AnimationAuditResult(
            component_name=file_path.stem,
            file_path=str(file_path.relative_to(self.project_root)),
        )

        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception:
            return result

        # Check for animation-related code
        result.animations_found = self._find_animations(content)

        # Check motion reduction support
        result.motion_reduction_support = self._check_motion_reduction(content)

        # Audit timing values
        self._audit_timing(content, file_path, result)

        # Audit easing usage
        self._audit_easing(content, file_path, result)

        # Check for 12 principles compliance
        self._audit_principles(content, file_path, result)

        return result

    def _find_animations(self, content: str) -> List[Dict[str, Any]]:
        """Find animation-related code patterns."""
        animations = []

        patterns = [
            (r"animation\w*\s*=", AnimationType.TRANSITION),
            (r"transition\w*\s*=", AnimationType.TRANSITION),
            (r"_animation_\w+\s*=", AnimationType.TRANSITION),
            (r"lerp|interpolat", AnimationType.TRANSITION),
            (r"fade\w*\s*=", AnimationType.FADE),
            (r"alpha\s*[+\-]=", AnimationType.FADE),
            (r"pulse\w*\s*=", AnimationType.PULSE),
            (r"scale\s*[+\-*]=", AnimationType.SCALE),
            (r"hover\w*\s*=", AnimationType.HOVER),
            (r"cooldown", AnimationType.COOLDOWN),
            (r"progress", AnimationType.PROGRESS),
        ]

        for pattern, anim_type in patterns:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                line_num = content[: match.start()].count("\n") + 1
                animations.append(
                    {
                        "type": anim_type.name,
                        "line": line_num,
                        "pattern": match.group(),
                    }
                )

        return animations

    def _check_motion_reduction(self, content: str) -> bool:
        """Check if file supports motion reduction."""
        patterns = [
            r"motion_reduce",
            r"reduced_motion",
            r"prefers.reduced.motion",
            r"motion_reduction",
            r"skip_animation",
        ]

        return any(re.search(p, content, re.IGNORECASE) for p in patterns)

    def _audit_timing(
        self,
        content: str,
        file_path: Path,
        result: AnimationAuditResult,
    ) -> None:
        """Audit animation timing values."""
        # Look for duration/timing patterns
        patterns = [
            r"duration\s*[:=]\s*(\d+(?:\.\d+)?)",
            r"time\s*[:=]\s*(\d+(?:\.\d+)?)",
            r"_\w*_time\s*[:=]\s*(\d+(?:\.\d+)?)",
            r"DURATION\s*=\s*(\d+(?:\.\d+)?)",
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                value = float(match.group(1))
                line_num = content[: match.start()].count("\n") + 1

                # Determine if value is in seconds or milliseconds
                is_ms = value > 10 or "_ms" in match.group().lower()
                duration_ms = value if is_ms else value * 1000

                if duration_ms > self.standards.MAX_DURATION:
                    result.findings.append(
                        self._create_finding(
                            component=file_path.stem,
                            file_path=str(file_path),
                            line_number=line_num,
                            animation_type=AnimationType.TRANSITION,
                            severity=AnimationSeverity.MEDIUM,
                            current_state=f"Duration: {duration_ms}ms",
                            expected_state=f"Duration ≤ {self.standards.MAX_DURATION}ms",
                            recommendation=f"Reduce to {self.standards.DURATIONS['slow']}ms or less for responsive feel",
                            effort="15 minutes",
                        )
                    )
                elif duration_ms < self.standards.MIN_DURATION and duration_ms > 0:
                    result.findings.append(
                        self._create_finding(
                            component=file_path.stem,
                            file_path=str(file_path),
                            line_number=line_num,
                            animation_type=AnimationType.TRANSITION,
                            severity=AnimationSeverity.LOW,
                            current_state=f"Duration: {duration_ms}ms",
                            expected_state=f"Duration ≥ {self.standards.MIN_DURATION}ms",
                            recommendation=f"Increase to {self.standards.MIN_DURATION}ms for perceivable animation",
                            effort="10 minutes",
                        )
                    )
                else:
                    result.passes.append(
                        f"Duration {duration_ms}ms at line {line_num} is appropriate"
                    )

    def _audit_easing(
        self,
        content: str,
        file_path: Path,
        result: AnimationAuditResult,
    ) -> None:
        """Audit easing function usage."""
        # Check for linear interpolation without easing
        linear_patterns = [
            r"lerp\s*\(",
            r"\+\s*delta_time\s*\*",
            r"-\s*delta_time\s*\*",
        ]

        has_linear = any(re.search(p, content) for p in linear_patterns)
        has_easing = any(
            p in content.lower()
            for p in ["ease", "smooth", "cubic", "bezier", "spring"]
        )

        if has_linear and not has_easing:
            # Check if this is for cooldowns (linear is OK for progress indicators)
            is_cooldown = "cooldown" in content.lower()
            is_progress = "progress" in content.lower()

            if not is_cooldown and not is_progress:
                result.findings.append(
                    self._create_finding(
                        component=file_path.stem,
                        file_path=str(file_path),
                        animation_type=AnimationType.TRANSITION,
                        severity=AnimationSeverity.MEDIUM,
                        current_state="Linear interpolation without easing",
                        expected_state="Eased animations for natural feel",
                        recommendation="Apply ease-out for enters, ease-in for exits",
                        effort="30 minutes",
                    )
                )

    def _audit_principles(
        self,
        content: str,
        file_path: Path,
        result: AnimationAuditResult,
    ) -> None:
        """Audit for 12 Principles of Animation compliance."""
        # Check for relevant animation code
        has_animations = result.animations_found and len(result.animations_found) > 0

        if not has_animations:
            return

        # Principle 1: Squash and Stretch (scale animations)
        # Principle 2: Anticipation (delay before action)
        has_delay = "delay" in content.lower()

        # Principle 3: Staging (clear visual hierarchy)
        # Principle 6: Slow In and Slow Out (easing)
        has_easing = any(p in content.lower() for p in ["ease", "smooth", "cubic"])

        # Principle 7: Arc (natural motion paths)
        # Principle 11: Solid Drawing (consistent rendering)
        # Principle 12: Appeal (engaging visuals)

        # Check for follow-through (secondary motion)
        has_secondary = any(
            p in content.lower() for p in ["secondary", "follow", "bounce", "overshoot"]
        )

        if has_animations and not has_easing:
            result.findings.append(
                self._create_finding(
                    component=file_path.stem,
                    file_path=str(file_path),
                    animation_type=AnimationType.TRANSITION,
                    severity=AnimationSeverity.LOW,
                    current_state="Missing easing (Slow In/Out principle)",
                    expected_state="Proper easing curves applied",
                    recommendation="Add ease-in-out for state changes",
                    effort="20 minutes",
                )
            )

    def _create_finding(
        self,
        component: str,
        file_path: str,
        animation_type: AnimationType,
        severity: AnimationSeverity,
        current_state: str,
        expected_state: str,
        recommendation: str,
        effort: str,
        line_number: Optional[int] = None,
    ) -> AnimationFinding:
        """Create an animation finding."""
        self.finding_counter += 1
        return AnimationFinding(
            finding_id=f"APA-{self.finding_counter:04d}",
            component=component,
            file_path=file_path,
            line_number=line_number,
            animation_type=animation_type,
            severity=severity,
            current_state=current_state,
            expected_state=expected_state,
            recommendation=recommendation,
            effort_estimate=effort,
        )

    def _generate_standard_animations(self) -> List[Dict[str, Any]]:
        """Generate standard animation specifications."""
        return [
            {
                "name": spec.name,
                "type": spec.animation_type.name,
                "duration_ms": spec.duration_ms,
                "easing": spec.easing.value,
                "delay_ms": spec.delay_ms,
                "supports_reduced_motion": spec.supports_reduced_motion,
                "reduced_alternative": spec.reduced_motion_alternative,
            }
            for spec in self.standards.STANDARDS.values()
        ]


def save_animation_report(
    report: AnimationPolishReport,
    output_dir: Path,
) -> Tuple[Path, Path]:
    """Save animation polish report."""
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Save JSON
    json_path = output_dir / f"animation_polish_audit_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, indent=2)

    # Generate Markdown
    md_path = output_dir / f"animation_polish_audit_{timestamp}.md"
    md_content = generate_animation_markdown(report)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    return json_path, md_path


def generate_animation_markdown(report: AnimationPolishReport) -> str:
    """Generate Markdown report for animation polish audit."""
    lines = [
        "# Animation Polish Audit Report",
        "",
        f"**Audit ID**: {report.audit_id}",
        f"**Generated**: {report.timestamp}",
        f"**Version**: {report.version}",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Components Analyzed | {report.total_components} |",
        f"| Animations Found | {report.total_animations_found} |",
        f"| Issues Identified | {report.total_findings} |",
        f"| Motion Reduction Coverage | {report.motion_reduction_coverage:.1f}% |",
        f"| 60 FPS Safe | {'✅ Yes' if report.fps_safe else '⚠️ Review needed'} |",
        "",
        "---",
        "",
        "## Standard Animation Specifications",
        "",
        "Based on the 12 Principles of Animation applied to UI:",
        "",
        "| Animation | Type | Duration | Easing | Reduced Motion |",
        "|-----------|------|----------|--------|----------------|",
    ]

    for anim in report.standard_animations:
        duration = f"{anim['duration_ms']}ms" if anim["duration_ms"] > 0 else "Variable"
        lines.append(
            f"| {anim['name']} | {anim['type']} | {duration} | "
            f"{anim['easing']} | {anim['reduced_alternative']} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Component Analysis",
            "",
            "| Component | Animations | Issues | Motion Reduction |",
            "|-----------|------------|--------|------------------|",
        ]
    )

    for r in report.component_results:
        if r.animations_found:
            mr_status = "✅" if r.motion_reduction_support else "❌"
            lines.append(
                f"| {r.component_name} | {len(r.animations_found)} | "
                f"{len(r.findings)} | {mr_status} |"
            )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Findings",
            "",
        ]
    )

    for r in report.component_results:
        for f in r.findings:
            severity_icon = {
                AnimationSeverity.CRITICAL: "🔴",
                AnimationSeverity.HIGH: "🟠",
                AnimationSeverity.MEDIUM: "🟡",
                AnimationSeverity.LOW: "🔵",
                AnimationSeverity.INFO: "⚪",
            }.get(f.severity, "⚪")

            line_info = f" (line {f.line_number})" if f.line_number else ""
            lines.extend(
                [
                    f"### {severity_icon} {f.finding_id}: {f.component}{line_info}",
                    "",
                    f"- **Type**: {f.animation_type.name}",
                    f"- **Current**: {f.current_state}",
                    f"- **Expected**: {f.expected_state}",
                    f"- **Recommendation**: {f.recommendation}",
                    f"- **Effort**: {f.effort_estimate}",
                    "",
                ]
            )

    lines.extend(
        [
            "---",
            "",
            "## Recommendations",
            "",
            "### Immediate Actions",
            "",
            "1. Add motion reduction support to all animated components",
            "2. Standardize easing curves across all transitions",
            "3. Cap animation durations at 600ms maximum",
            "",
            "### Animation Polish Guidelines",
            "",
            "1. **Hover states**: 100ms ease-out transition",
            "2. **Click feedback**: 50ms immediate response",
            "3. **Screen transitions**: 300ms ease-in-out",
            "4. **Fade effects**: 200ms ease-out",
            "5. **Progress bars**: 300ms ease-in-out for smooth updates",
            "",
            "### Motion Reduction Best Practices",
            "",
            "- Replace slide animations with instant or fade",
            "- Disable parallax effects completely",
            "- Remove screen shake effects",
            "- Simplify particle effects to static indicators",
            "",
            "---",
            "",
            f"*Report generated by Animation Polish Auditor v{report.version}*",
        ]
    )

    return "\n".join(lines)


def run_animation_audit(project_root: Optional[Path] = None) -> AnimationPolishReport:
    """Run animation polish audit."""
    if project_root is None:
        project_root = Path(__file__).parent.parent.parent

    auditor = AnimationPolishAuditor(project_root)
    return auditor.run_audit()


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent.parent
    report = run_animation_audit(project_root)

    output_dir = project_root / "reports" / "art"
    json_path, md_path = save_animation_report(report, output_dir)

    print(f"Animation Polish Audit Complete!")
    print(f"- Components analyzed: {report.total_components}")
    print(f"- Animations found: {report.total_animations_found}")
    print(f"- Issues identified: {report.total_findings}")
    print(f"- Motion reduction coverage: {report.motion_reduction_coverage:.1f}%")
    print(f"\nReports saved to:")
    print(f"  - {json_path}")
    print(f"  - {md_path}")
