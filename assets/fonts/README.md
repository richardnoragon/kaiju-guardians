# Font Assets for Kaiju Guardians

## Overview

This directory contains fonts required for multi-language support in Kaiju Guardians.
The game supports the following languages:

- English (en)
- Spanish (es)
- French (fr)
- German (de)
- Japanese (ja)

## Required Fonts

### Latin Languages (en, es, fr, de)

**Primary Font Stack:**

1. **Roboto** (Primary) - Google Fonts
2. **Inter** (Fallback) - Google Fonts
3. **Open Sans** (Secondary Fallback) - Google Fonts

**Download Links:**

- Roboto: https://fonts.google.com/specimen/Roboto
- Inter: https://fonts.google.com/specimen/Inter
- Open Sans: https://fonts.google.com/specimen/Open+Sans

### Japanese (ja)

**Primary Font Stack:**

1. **Noto Sans JP** (Primary) - Google Fonts
2. **Noto Sans CJK JP** (Fallback) - Google Noto Fonts
3. **Source Han Sans JP** (Secondary Fallback) - Adobe Fonts

**Download Links:**

- Noto Sans JP: https://fonts.google.com/noto/specimen/Noto+Sans+JP
- Noto Sans CJK: https://github.com/googlefonts/noto-cjk/releases

## Directory Structure

```
assets/fonts/
├── README.md           # This file
├── fonts.yaml          # Font configuration
├── latin/              # Latin script fonts
│   ├── Roboto/
│   │   ├── Roboto-Regular.ttf
│   │   ├── Roboto-Bold.ttf
│   │   ├── Roboto-Italic.ttf
│   │   └── Roboto-BoldItalic.ttf
│   ├── Inter/
│   │   ├── Inter-Regular.ttf
│   │   ├── Inter-Bold.ttf
│   │   └── ...
│   └── OpenSans/
│       └── ...
└── cjk/                # CJK script fonts
    ├── NotoSansJP/
    │   ├── NotoSansJP-Regular.otf
    │   ├── NotoSansJP-Bold.otf
    │   └── ...
    └── NotoSansCJK/
        └── ...
```

## Installation Instructions

### Automatic Installation (Recommended)

Run the font installer script:

```bash
python scripts/localization/install_fonts.py
```

This will download and extract all required fonts to the correct directories.

### Manual Installation

1. Download fonts from the links above
2. Extract to the appropriate subdirectory (`latin/` or `cjk/`)
3. Run font verification:

```bash
python scripts/localization/verify_fonts.py
```

## Font Licensing

All recommended fonts use open-source licenses:

| Font            | License                   |
| --------------- | ------------------------- |
| Roboto          | Apache License 2.0        |
| Inter           | SIL Open Font License 1.1 |
| Open Sans       | Apache License 2.0        |
| Noto Sans       | SIL Open Font License 1.1 |
| Noto Sans CJK   | SIL Open Font License 1.1 |
| Source Han Sans | SIL Open Font License 1.1 |

**Note:** Always verify font licenses before distribution.

## Usage in Code

```python
from kaiju_guardians.localization import FontManager

# Initialize font manager
font_manager = FontManager()

# Get font for specific language
font_path = font_manager.get_font_for_language('ja', style='regular')

# Get font stack (with fallbacks)
font_stack = font_manager.get_font_stack('ja')
```

## Font Size Guidelines

| UI Element    | Base Size (px) | Min Size (px) | Notes                          |
| ------------- | -------------- | ------------- | ------------------------------ |
| Headings      | 32             | 24            | Scale with UI scale setting    |
| Body Text     | 18             | 14            | Primary readable text          |
| Button Labels | 16             | 12            | Interactive elements           |
| Captions      | 14             | 10            | Secondary information          |
| HUD Elements  | 16             | 12            | Always visible during gameplay |

### CJK Adjustments

For Japanese (and other CJK languages), font sizes should be increased by approximately 15% for equivalent readability:

| UI Element    | Latin Size | CJK Size |
| ------------- | ---------- | -------- |
| Headings      | 32px       | 37px     |
| Body Text     | 18px       | 21px     |
| Button Labels | 16px       | 18px     |

## Troubleshooting

### Font Not Found

If the FontManager cannot find a font:

1. Verify the font file exists in the correct directory
2. Check file permissions
3. Verify the font format (TTF or OTF)
4. Run `verify_fonts.py` to diagnose issues

### Rendering Issues

If text appears incorrectly:

1. Verify the correct font is being loaded for the language
2. Check character encoding (UTF-8)
3. Verify the font supports the required Unicode ranges

### Performance

For optimal performance:

- Pre-load fonts during game initialization
- Cache rendered text surfaces
- Use font atlases for frequently used text

## Related Documentation

- [Localization System](../../docs/technical/localization/localization_system.md)
- [UI Text Guidelines](../../docs/technical/localization/ui_text_guidelines.md)
- [Translation Workflow](../../docs/technical/localization/translation_workflow.md)
