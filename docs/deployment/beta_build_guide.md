# Beta Build Guide

**Version**: 1.0  
**Created**: 2025-12-23  
**Phase**: 6.1 Beta Build Preparation  
**Author**: Kaiju Guardians Development Team

---

## Overview

This guide covers the process of creating, packaging, and distributing beta builds of Kaiju Guardians: Earth's Protectors for all supported platforms.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Build Process](#build-process)
3. [Platform-Specific Instructions](#platform-specific-instructions)
4. [Crash Reporting Setup](#crash-reporting-setup)
5. [Quality Assurance Checklist](#quality-assurance-checklist)
6. [Distribution](#distribution)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements (Build Machine)

| Component  | Requirement                                |
| ---------- | ------------------------------------------ |
| Python     | 3.10+                                      |
| RAM        | 8 GB minimum                               |
| Disk Space | 10 GB free                                 |
| OS         | Windows 10/11, macOS 11+, or Ubuntu 20.04+ |

### Required Tools

```bash
# Core dependencies
pip install pygame-ce>=2.5.0 pygame-gui>=0.6.0 numpy>=2.0.0 pillow>=11.0.0

# Build tools
pip install pyinstaller>=6.0.0 setuptools wheel

# Development tools (optional)
pip install pytest black pylint mypy
```

### Environment Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/richardnoragon/kaiju-guardians.git
   cd kaiju-guardians
   ```

2. Create virtual environment:

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

---

## Build Process

### Quick Start

```bash
# Run the beta build finalization script
python scripts/build/finalize_beta_build.py --version 0.1.0 --platform all
```

### Step-by-Step Process

#### 1. Pre-Build Validation

Run all pre-build checks:

```bash
python scripts/build/finalize_beta_build.py --dry-run
```

This validates:

- Python version compatibility
- Required dependencies
- File structure integrity
- Crash reporter configuration
- Asset availability
- Unit test status

#### 2. Generate Platform Configurations

```bash
python -c "from scripts.build.platform_builds import generate_all_platform_configs; generate_all_platform_configs()"
```

This creates PyInstaller spec files in `build/specs/`:

- `kaiju_guardians_windows-x64.spec`
- `kaiju_guardians_macos-x64.spec`
- `kaiju_guardians_macos-arm64.spec`
- `kaiju_guardians_linux-x64.spec`

#### 3. Build for Target Platform

```bash
# Windows
python scripts/build/finalize_beta_build.py --platform windows

# macOS
python scripts/build/finalize_beta_build.py --platform macos

# Linux
python scripts/build/finalize_beta_build.py --platform linux

# All platforms
python scripts/build/finalize_beta_build.py --platform all
```

#### 4. Verify Build Artifacts

Check the `dist/beta/` directory:

```
dist/beta/
├── windows/
│   ├── kaiju-guardians-0.1.0-windows.zip
│   └── build_manifest.json
├── macos/
│   ├── kaiju-guardians-0.1.0-macos.zip
│   └── build_manifest.json
├── linux/
│   ├── kaiju-guardians-0.1.0-linux.zip
│   └── build_manifest.json
└── beta_build_report.json
```

---

## Platform-Specific Instructions

### Windows (64-bit)

**Target Systems**: Windows 10/11 (64-bit)

**Requirements**:

- Microsoft Visual C++ Redistributable 2019+
- DirectX 9.0c or later

**Build Command**:

```bash
python scripts/build/finalize_beta_build.py --platform windows --version 0.1.0
```

**Testing**:

```powershell
cd dist\beta\windows
Expand-Archive kaiju-guardians-0.1.0-windows.zip -DestinationPath test
.\test\KaijuGuardians.exe
```

**Known Issues**:

- Some antivirus software may flag unsigned executables

### macOS (Intel & Apple Silicon)

**Target Systems**:

- macOS 11 Big Sur or later
- Intel x64 and Apple M1/M2/M3 (ARM64)

**Build Commands**:

```bash
# Intel Mac
python scripts/build/finalize_beta_build.py --platform macos

# Universal binary requires building on both architectures and using lipo
```

**Testing**:

```bash
cd dist/beta/macos
unzip kaiju-guardians-0.1.0-macos.zip
open "Kaiju Guardians.app"
```

**Code Signing** (Production):

```bash
# Requires Apple Developer certificate
codesign --deep --force --sign "Developer ID Application: YOUR_ID" "Kaiju Guardians.app"
```

**Known Issues**:

- First launch may require Security & Privacy approval
- Notarization required for distribution outside App Store

### Linux (Ubuntu/Debian)

**Target Systems**:

- Ubuntu 20.04+
- Debian 11+
- Other distros with similar glibc versions

**System Dependencies**:

```bash
sudo apt-get install libsdl2-2.0-0 libsdl2-image-2.0-0 libsdl2-mixer-2.0-0 libsdl2-ttf-2.0-0
```

**Build Command**:

```bash
python scripts/build/finalize_beta_build.py --platform linux --version 0.1.0
```

**Testing**:

```bash
cd dist/beta/linux
unzip kaiju-guardians-0.1.0-linux.zip
chmod +x "Kaiju Guardians/kaiju-guardians"
./kaiju\ Guardians/kaiju-guardians
```

**AppImage Creation** (Optional):

```bash
# Requires appimagetool
appimagetool "Kaiju Guardians" kaiju-guardians-0.1.0-x86_64.AppImage
```

---

## Crash Reporting Setup

### Configuration

The crash reporter is configured in `config/crash_reporter.json`:

```json
{
  "service": "local_only",
  "service_dsn": "",
  "service_environment": "beta",
  "collect_system_info": true,
  "collect_user_actions": true,
  "collect_breadcrumbs": true,
  "anonymize_paths": true,
  "max_action_history": 10,
  "output_dir": "reports/crashes",
  "enabled": true
}
```

### Service Options

| Service      | Description            | Configuration            |
| ------------ | ---------------------- | ------------------------ |
| `local_only` | Stores crashes locally | Default, no extra config |
| `sentry`     | Sentry.io integration  | Requires `service_dsn`   |
| `bugsnag`    | BugSnag integration    | Requires `service_dsn`   |
| `rollbar`    | Rollbar integration    | Requires `service_dsn`   |

### Enabling Remote Reporting (Production)

1. Create account with chosen service
2. Get DSN/API key
3. Update `crash_reporter.json`:
   ```json
   {
     "service": "sentry",
     "service_dsn": "https://xxx@xxx.ingest.sentry.io/xxx"
   }
   ```

### Privacy Compliance

All crash reports are:

- Anonymized (user paths redacted)
- GDPR/CCPA compliant
- Rate limited (5/min, 50/session)
- Stored locally before upload

### Collected Data

| Data Type      | Description       | Privacy           |
| -------------- | ----------------- | ----------------- |
| Stack trace    | Exception details | Paths anonymized  |
| System info    | OS, RAM, GPU      | No PII            |
| User actions   | Last 10 actions   | Action names only |
| Gameplay state | Zone, characters  | Game state only   |

---

## Quality Assurance Checklist

### Pre-Build Checklist

- [ ] All unit tests passing
- [ ] No critical lint errors
- [ ] Version numbers consistent
- [ ] Crash reporter configured
- [ ] Assets complete

### Post-Build Checklist

#### Functionality Testing

- [ ] Game launches successfully
- [ ] Main menu displays correctly
- [ ] Settings menu functional
- [ ] Tutorial completes without errors
- [ ] Single player mode works
- [ ] Local co-op works (if applicable)
- [ ] Save/load functionality
- [ ] All 3 characters playable
- [ ] First 3 zones accessible

#### Crash Reporter Testing

- [ ] Crash reporter initializes on startup
- [ ] Test crash generates report
- [ ] Report contains all expected data
- [ ] User actions recorded
- [ ] Breadcrumbs captured

#### Platform-Specific Testing

Windows:

- [ ] Runs on Windows 10
- [ ] Runs on Windows 11
- [ ] Controller support works
- [ ] Audio functions correctly

macOS:

- [ ] Runs on Intel Mac
- [ ] Runs on Apple Silicon
- [ ] Retina display support
- [ ] Trackpad navigation

Linux:

- [ ] Runs on Ubuntu 20.04
- [ ] Audio via PulseAudio
- [ ] Gamepad support

---

## Distribution

### Beta Distribution Channels

1. **Itch.io** (Primary)

   - Create project page
   - Upload builds with butler:
     ```bash
     butler push dist/beta/windows kaijuguardians/kaiju-guardians:windows-beta
     butler push dist/beta/macos kaijuguardians/kaiju-guardians:macos-beta
     butler push dist/beta/linux kaijuguardians/kaiju-guardians:linux-beta
     ```

2. **Steam Playtest** (If approved)

   - Requires Steamworks account
   - Use Steam depot configuration

3. **Direct Download**
   - Host on CDN (CloudFlare, AWS S3)
   - Provide checksums for verification

### Build Manifest

Each build includes a `build_manifest.json` with:

```json
{
  "game": "Kaiju Guardians: Earth's Protectors",
  "version": "0.1.0",
  "build_number": "20251223.1430",
  "platform": "windows",
  "checksum_sha256": "abc123...",
  "features": ["tutorial", "zone_temple_of_titans", ...],
  "crash_reporting": {
    "enabled": true,
    "captures_100_percent": true
  }
}
```

---

## Troubleshooting

### Build Failures

**"Module not found" errors**:

```bash
pip install -r requirements.txt
```

**PyInstaller not found**:

```bash
pip install pyinstaller
```

**Permission denied (macOS/Linux)**:

```bash
chmod +x dist/beta/*/kaiju-guardians
```

### Runtime Issues

**Black screen on launch**:

- Check GPU drivers are up to date
- Try windowed mode: `--windowed`

**Audio not working**:

- Linux: Install PulseAudio
- Check system volume

**Controller not detected**:

- Connect before launching game
- Check controller is supported

### Crash Reporter Issues

**Reports not generating**:

1. Check `config/crash_reporter.json` exists
2. Verify `enabled: true`
3. Check write permissions for `reports/crashes/`

**Remote upload failing**:

1. Verify DSN is correct
2. Check network connectivity
3. Reports will queue locally for retry

---

## Support

- **GitHub Issues**: https://github.com/richardnoragon/kaiju-guardians/issues
- **Discord**: #beta-support channel
- **Email**: support@kaijuguardians.com

---

_Last Updated: 2025-12-23_
