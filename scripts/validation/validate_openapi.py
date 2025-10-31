"""Validate the OpenAPI specification used for UX beta clients.

The validator performs a focused set of structural checks tailored to the
project's beta workflows. It avoids heavyweight dependencies so it can run
in CI and local developer environments without additional packages.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

try:
    import yaml  # type: ignore
except ModuleNotFoundError as exc:  # pragma: no cover - import guard
    raise SystemExit(
        "PyYAML is required for validate_openapi.py. "
        "Install it with 'pip install PyYAML'."
    ) from exc


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SPEC = REPO_ROOT.joinpath(
    "specs",
    "002-ux-beta-readiness",
    "contracts",
    "openapi.yaml",
)


@dataclass
class CheckResult:
    """Represents a validation check outcome."""

    name: str
    status: str
    details: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status,
            "details": self.details,
        }


def load_spec(spec_path: Path) -> Dict[str, Any]:
    if not spec_path.exists():
        raise FileNotFoundError(f"Spec file not found: {spec_path}")
    with spec_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError("OpenAPI document must be a mapping at the root level")
    return data


def _check_openapi_version(document: Dict[str, Any]) -> CheckResult:
    version = document.get("openapi")
    if isinstance(version, str) and version.startswith("3."):
        return CheckResult("openapi_version", "passed", f"OpenAPI {version}")
    return CheckResult(
        "openapi_version",
        "failed",
        f"Expected version 3.x, found {version!r}",
    )


def _check_info_section(document: Dict[str, Any]) -> CheckResult:
    info = document.get("info")
    if isinstance(info, dict) and info.get("title") and info.get("version"):
        title = info.get("title")
        version = info.get("version")
        return CheckResult("info_section", "passed", f"{title} v{version}")
    return CheckResult(
        "info_section",
        "failed",
        "Missing info.title or info.version",
    )


def _check_servers(document: Dict[str, Any]) -> CheckResult:
    servers = document.get("servers")
    if isinstance(servers, list) and servers:
        return CheckResult(
            "servers",
            "passed",
            f"{len(servers)} server entries",
        )
    return CheckResult("servers", "failed", "No server entries defined")


def _has_success_response(operation: Any) -> bool:
    if not isinstance(operation, dict):
        return False
    responses = operation.get("responses")
    if not isinstance(responses, dict) or not responses:
        return False
    return any(code.startswith("2") or code == "default" for code in responses)


def _path_issues_for_item(path_key: str, path_item: Any) -> List[str]:
    if not isinstance(path_item, dict):
        return [f"{path_key} (invalid)"]

    operations = [
        (method, operation)
        for method, operation in path_item.items()
        if not method.startswith("x-")
    ]
    if not operations:
        return [f"{path_key} (no operations)"]

    issues: List[str] = []
    for method, operation in operations:
        if not _has_success_response(operation):
            issues.append(f"{path_key}#{method}")
    return issues


def _check_paths(document: Dict[str, Any]) -> CheckResult:
    paths = document.get("paths")
    if not isinstance(paths, dict) or not paths:
        return CheckResult("paths", "failed", "Paths section missing or empty")

    issues: List[str] = []
    for path_key, path_item in paths.items():
        issues.extend(_path_issues_for_item(path_key, path_item))

    if issues:
        detail = ", ".join(sorted(issues)[:10])
        if len(issues) > 10:
            detail += f" (+{len(issues) - 10} more)"
        return CheckResult(
            "paths",
            "failed",
            f"Responses missing or invalid operations: {detail}",
        )

    return CheckResult(
        "paths",
        "passed",
        f"{len(paths)} path objects validated",
    )


def _check_components(document: Dict[str, Any]) -> CheckResult:
    components = document.get("components")
    if not isinstance(components, dict):
        return CheckResult(
            "components",
            "failed",
            "Components section missing",
        )

    schemas = components.get("schemas")
    if not isinstance(schemas, dict) or not schemas:
        return CheckResult(
            "components",
            "failed",
            "components.schemas missing",
        )

    missing_type: List[str] = []
    for schema_name, schema_body in schemas.items():
        if not isinstance(schema_body, dict):
            missing_type.append(f"{schema_name} (not an object)")
            continue
        if not any(key in schema_body for key in ("type", "allOf", "oneOf", "anyOf")):
            missing_type.append(schema_name)

    if missing_type:
        detail = ", ".join(sorted(missing_type))
        return CheckResult(
            "components",
            "failed",
            f"Schemas missing type: {detail}",
        )

    return CheckResult(
        "components",
        "passed",
        f"{len(schemas)} schemas validated",
    )


def _iter_request_operations(
    paths: Dict[str, Any],
) -> Iterable[Tuple[str, str, Any]]:
    for path_key, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method, operation in path_item.items():
            if method.startswith("x-"):
                continue
            yield path_key, method, operation


def _check_request_bodies(document: Dict[str, Any]) -> CheckResult:
    paths = document.get("paths")
    if not isinstance(paths, dict):
        return CheckResult(
            "request_bodies",
            "failed",
            "Paths section missing",
        )

    issues: List[str] = []
    for path_key, method, operation in _iter_request_operations(paths):
        if not isinstance(operation, dict):
            issues.append(f"{path_key}#{method}")
            continue
        request_body = operation.get("requestBody")
        if not request_body:
            continue
        if not isinstance(request_body, dict):
            issues.append(f"{path_key}#{method}")
            continue
        content = request_body.get("content")
        if not isinstance(content, dict) or not content:
            issues.append(f"{path_key}#{method}")

    if issues:
        detail = ", ".join(sorted(issues))
        return CheckResult(
            "request_bodies",
            "failed",
            f"Missing content definitions: {detail}",
        )

    return CheckResult(
        "request_bodies",
        "passed",
        "All request bodies define content",
    )


def run_checks(document: Dict[str, Any]) -> List[CheckResult]:
    return [
        _check_openapi_version(document),
        _check_info_section(document),
        _check_servers(document),
        _check_paths(document),
        _check_components(document),
        _check_request_bodies(document),
    ]


def build_report(spec_path: Path, checks: Iterable[CheckResult]) -> Dict[str, Any]:
    check_list = list(checks)
    failures = [check for check in check_list if check.status != "passed"]
    summary = {
        "total": len(check_list),
        "passed": len(check_list) - len(failures),
        "failed": len(failures),
    }
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "spec_path": str(spec_path.relative_to(REPO_ROOT)),
        "summary": summary,
        "checks": [check.to_dict() for check in check_list],
        "status": "passed" if not failures else "failed",
    }


def parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate an OpenAPI document for UX beta readiness"
    )
    parser.add_argument(
        "spec",
        type=Path,
        nargs="?",
        default=DEFAULT_SPEC,
        help="Path to an OpenAPI YAML document",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "Optional path for a JSON report " "(default: reports/ux/uploads/..." ")"
        ),
    )
    parser.add_argument(
        "--fail-on-warning",
        action="store_true",
        help="Return a non-zero exit code when any check fails",
    )
    return parser.parse_args(list(argv))


def resolve_output_path(output_arg: Path | None) -> Path:
    if output_arg:
        return output_arg
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    filename = f"openapi_client_validation_{timestamp}.json"
    uploads_dir = REPO_ROOT / "reports" / "ux" / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    return uploads_dir / filename


def write_report(report_path: Path, payload: Dict[str, Any]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    try:
        document = load_spec(args.spec)
    except (FileNotFoundError, ValueError) as exc:
        logging.error("Failed to load spec: %s", exc)
        return 1

    checks = run_checks(document)
    report = build_report(args.spec, checks)
    output_path = resolve_output_path(args.output)
    write_report(output_path, report)

    for check in report["checks"]:
        logging.info("%s: %s", check["name"], check["status"])

    logging.info("Report written to %s", output_path.relative_to(REPO_ROOT))

    if report["status"] != "passed" and args.fail_on_warning:
        return 1

    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
