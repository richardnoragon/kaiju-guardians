from pathlib import Path

from scripts.ux.update_ux_checklist import resolve_specify_feature


def test_resolve_specify_feature_uses_latest_feature_dir(tmp_path: Path) -> None:
    specs_dir = tmp_path / "specs"
    (specs_dir / "002-ux-beta-readiness").mkdir(parents=True)
    (specs_dir / "003-accounts").mkdir(parents=True)

    assert resolve_specify_feature(tmp_path) == "003-accounts"
