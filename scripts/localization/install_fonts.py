#!/usr/bin/env python3
"""
Font Installer for Kaiju Guardians

Downloads and installs required fonts for multi-language support.
Fonts are downloaded from Google Fonts and other open-source repositories.

Usage:
    python scripts/localization/install_fonts.py [--language LANG] [--all]

Options:
    --language LANG    Install fonts for specific language (e.g., ja, de)
    --all              Install fonts for all supported languages
    --verify           Only verify existing fonts, don't download
    --force            Re-download even if fonts exist
"""

import argparse
import hashlib
import io
import os
import shutil
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class FontDownload:
    """Font download configuration."""

    name: str
    url: str
    extract_path: str
    checksum: Optional[str] = None  # SHA256 for verification


# Google Fonts download URLs (using GitHub mirrors for reliability)
FONT_DOWNLOADS = {
    # Latin fonts
    "roboto": FontDownload(
        name="Roboto",
        url="https://github.com/googlefonts/roboto/releases/download/v2.138/roboto-unhinted.zip",
        extract_path="latin/Roboto",
    ),
    "inter": FontDownload(
        name="Inter",
        url="https://github.com/rsms/inter/releases/download/v4.0/Inter-4.0.zip",
        extract_path="latin/Inter",
    ),
    "open-sans": FontDownload(
        name="Open Sans",
        url="https://github.com/googlefonts/opensans/releases/download/v1.10/OpenSans-v1.10.zip",
        extract_path="latin/OpenSans",
    ),
    # CJK fonts
    "noto-sans-jp": FontDownload(
        name="Noto Sans JP",
        url="https://github.com/googlefonts/noto-cjk/releases/download/Sans2.004/08_NotoSansJP.zip",
        extract_path="cjk/NotoSansJP",
    ),
    "noto-sans-kr": FontDownload(
        name="Noto Sans KR",
        url="https://github.com/googlefonts/noto-cjk/releases/download/Sans2.004/06_NotoSansKR.zip",
        extract_path="cjk/NotoSansKR",
    ),
    "noto-sans-sc": FontDownload(
        name="Noto Sans SC",
        url="https://github.com/googlefonts/noto-cjk/releases/download/Sans2.004/03_NotoSansSC.zip",
        extract_path="cjk/NotoSansSC",
    ),
}

# Language to required fonts mapping
LANGUAGE_FONTS = {
    "en": ["roboto", "inter", "open-sans"],
    "es": ["roboto", "inter", "open-sans"],
    "fr": ["roboto", "inter", "open-sans"],
    "de": ["roboto", "inter", "open-sans"],
    "it": ["roboto", "inter", "open-sans"],
    "pt": ["roboto", "inter", "open-sans"],
    "ja": ["roboto", "noto-sans-jp"],
    "ko": ["roboto", "noto-sans-kr"],
    "zh": ["roboto", "noto-sans-sc"],
}


def get_fonts_dir() -> Path:
    """Get the fonts directory path."""
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    return project_root / "assets" / "fonts"


def download_font(font_id: str, fonts_dir: Path, force: bool = False) -> bool:
    """
    Download and extract a font.

    Args:
        font_id: Font identifier from FONT_DOWNLOADS
        fonts_dir: Base fonts directory
        force: Re-download even if exists

    Returns:
        True if successful, False otherwise
    """
    if font_id not in FONT_DOWNLOADS:
        print(f"  ❌ Unknown font: {font_id}")
        return False

    font = FONT_DOWNLOADS[font_id]
    extract_path = fonts_dir / font.extract_path

    # Check if already installed
    if extract_path.exists() and not force:
        # Check if directory has font files
        font_files = list(extract_path.glob("**/*.ttf")) + list(
            extract_path.glob("**/*.otf")
        )
        if font_files:
            print(f"  ✓ {font.name} already installed ({len(font_files)} files)")
            return True

    print(f"  ⬇ Downloading {font.name}...")

    try:
        # Download the zip file
        with urllib.request.urlopen(font.url, timeout=60) as response:
            data = response.read()

        # Verify checksum if provided
        if font.checksum:
            actual_hash = hashlib.sha256(data).hexdigest()
            if actual_hash != font.checksum:
                print(f"  ❌ Checksum mismatch for {font.name}")
                return False

        # Extract the zip
        print(f"  📦 Extracting {font.name}...")
        extract_path.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            # Extract only font files (ttf, otf)
            font_count = 0
            for member in zf.namelist():
                if member.lower().endswith((".ttf", ".otf")):
                    # Flatten directory structure - extract to target dir
                    filename = os.path.basename(member)
                    if filename:  # Skip directories
                        target_path = extract_path / filename
                        with zf.open(member) as src, open(target_path, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                        font_count += 1

        print(f"  ✓ {font.name} installed ({font_count} files)")
        return True

    except urllib.error.URLError as e:
        print(f"  ❌ Download failed for {font.name}: {e}")
        return False
    except zipfile.BadZipFile:
        print(f"  ❌ Invalid zip file for {font.name}")
        return False
    except Exception as e:
        print(f"  ❌ Error installing {font.name}: {e}")
        return False


def verify_fonts(fonts_dir: Path) -> dict:
    """
    Verify installed fonts.

    Returns:
        Dictionary mapping font_id to (installed: bool, file_count: int)
    """
    results = {}

    for font_id, font in FONT_DOWNLOADS.items():
        extract_path = fonts_dir / font.extract_path
        if extract_path.exists():
            font_files = list(extract_path.glob("**/*.ttf")) + list(
                extract_path.glob("**/*.otf")
            )
            results[font_id] = (True, len(font_files))
        else:
            results[font_id] = (False, 0)

    return results


def install_for_language(language: str, fonts_dir: Path, force: bool = False) -> bool:
    """Install fonts for a specific language."""
    if language not in LANGUAGE_FONTS:
        print(f"❌ Unsupported language: {language}")
        print(f"   Supported: {', '.join(LANGUAGE_FONTS.keys())}")
        return False

    print(f"\n📚 Installing fonts for {language}...")

    required_fonts = LANGUAGE_FONTS[language]
    success = True

    for font_id in required_fonts:
        if not download_font(font_id, fonts_dir, force):
            success = False

    return success


def install_all_fonts(fonts_dir: Path, force: bool = False) -> bool:
    """Install all fonts for all languages."""
    print("\n📚 Installing all fonts...")

    # Get unique fonts across all languages
    all_fonts = set()
    for fonts in LANGUAGE_FONTS.values():
        all_fonts.update(fonts)

    success = True
    for font_id in sorted(all_fonts):
        if not download_font(font_id, fonts_dir, force):
            success = False

    return success


def print_verification_report(fonts_dir: Path):
    """Print font verification report."""
    print("\n" + "=" * 60)
    print("FONT VERIFICATION REPORT")
    print("=" * 60)

    results = verify_fonts(fonts_dir)

    total = len(results)
    installed = sum(1 for (is_installed, _) in results.values() if is_installed)

    print(f"\nInstalled: {installed}/{total}")
    print()

    # Group by status
    print("Installed Fonts:")
    for font_id, (is_installed, count) in sorted(results.items()):
        if is_installed:
            font_name = FONT_DOWNLOADS[font_id].name
            print(f"  ✓ {font_name}: {count} files")

    missing = [
        (fid, fn)
        for fid, (installed, _) in results.items()
        if not installed
        for fn in [FONT_DOWNLOADS[fid].name]
    ]

    if missing:
        print("\nMissing Fonts:")
        for font_id, font_name in missing:
            print(f"  ✗ {font_name}")

    # Language coverage
    print("\n" + "-" * 40)
    print("Language Coverage:")

    for lang, required in LANGUAGE_FONTS.items():
        missing_for_lang = [
            fid for fid in required if not results.get(fid, (False, 0))[0]
        ]
        if missing_for_lang:
            status = f"⚠ Missing: {', '.join(missing_for_lang)}"
        else:
            status = "✓ Complete"
        print(f"  {lang}: {status}")


def main():
    parser = argparse.ArgumentParser(
        description="Install fonts for Kaiju Guardians localization"
    )
    parser.add_argument("--language", "-l", help="Install fonts for specific language")
    parser.add_argument(
        "--all", "-a", action="store_true", help="Install fonts for all languages"
    )
    parser.add_argument(
        "--verify", "-v", action="store_true", help="Only verify existing fonts"
    )
    parser.add_argument(
        "--force", "-f", action="store_true", help="Re-download even if fonts exist"
    )

    args = parser.parse_args()
    fonts_dir = get_fonts_dir()

    print("=" * 60)
    print("KAIJU GUARDIANS FONT INSTALLER")
    print("=" * 60)
    print(f"Fonts directory: {fonts_dir}")

    # Verify only mode
    if args.verify:
        print_verification_report(fonts_dir)
        return 0

    # Install mode
    success = True

    if args.all:
        success = install_all_fonts(fonts_dir, args.force)
    elif args.language:
        success = install_for_language(args.language, fonts_dir, args.force)
    else:
        # Default: install for primary languages (en, ja)
        print("\nNo language specified. Installing for primary languages...")
        success = install_for_language("en", fonts_dir, args.force)
        success = install_for_language("ja", fonts_dir, args.force) and success

    # Print verification report
    print_verification_report(fonts_dir)

    if success:
        print("\n✓ Font installation complete!")
        return 0
    else:
        print("\n⚠ Some fonts failed to install. Check errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
