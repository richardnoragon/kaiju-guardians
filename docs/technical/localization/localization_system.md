# Kaiju Guardians Localization System

## Overview

The Kaiju Guardians localization system provides comprehensive internationalization (i18n) support for the game, enabling translation into multiple languages while maintaining UI consistency and performance.

## Supported Languages

| Language | Code | Script | Status     |
| -------- | ---- | ------ | ---------- |
| English  | `en` | Latin  | ✅ Primary |
| Spanish  | `es` | Latin  | 📋 Planned |
| French   | `fr` | Latin  | 📋 Planned |
| German   | `de` | Latin  | 📋 Planned |
| Japanese | `ja` | CJK    | 📋 Planned |

## Architecture

### Component Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    Application Layer                            │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   UI Code    │  │  Tutorial    │  │   Dialogue   │          │
│  │              │  │   System     │  │   System     │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                 │                 │                   │
│         ▼                 ▼                 ▼                   │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │              LocalizationManager (Singleton)                ││
│  │  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           ││
│  │  │ get_text()  │ │set_language │ │ get_plural()│           ││
│  │  └─────────────┘ └─────────────┘ └─────────────┘           ││
│  └─────────────────────────────────────────────────────────────┘│
│                              │                                   │
│  ┌───────────────────────────┼───────────────────────────────┐  │
│  │                           ▼                               │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │  │
│  │  │TextExpander │  │ FontManager │  │ RTL Handler │       │  │
│  │  │ (Testing)   │  │             │  │  (Future)   │       │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘       │  │
│  └───────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│                      Data Layer                                  │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  assets/data/localization/                                  ││
│  │  ├── ui_catalog.json         # Master string catalog        ││
│  │  ├── en/ui_strings.json      # English translations         ││
│  │  ├── es/ui_strings.json      # Spanish translations         ││
│  │  ├── fr/ui_strings.json      # French translations          ││
│  │  ├── de/ui_strings.json      # German translations          ││
│  │  └── ja/ui_strings.json      # Japanese translations        ││
│  └─────────────────────────────────────────────────────────────┘│
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  assets/fonts/                                              ││
│  │  ├── fonts.yaml              # Font configuration           ││
│  │  ├── latin/                  # Latin script fonts           ││
│  │  └── cjk/                    # CJK script fonts             ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

### Key Components

#### 1. LocalizationManager

Central manager for all localization operations.

**Location:** `src/kaiju_guardians/localization/localization_manager.py`

**Key Features:**

- Singleton pattern for global access
- Lazy loading of translation files
- Caching for performance
- Interpolation support (`{name}` placeholders)
- Pluralization with CLDR categories

**Usage:**

```python
from kaiju_guardians.localization import get_text, set_language

# Get localized text
button_text = get_text("start_game")  # Returns "Start Game" or localized version

# With interpolation
welcome = get_text("welcome_player", name="Godzilla")  # "Welcome, Godzilla!"

# Change language
set_language("ja")
```

#### 2. TextExpander

Testing utility for simulating text expansion in different languages.

**Location:** `src/kaiju_guardians/localization/text_expander.py`

**Key Features:**

- Language-specific expansion patterns
- Visual width estimation
- Layout overflow detection
- German, French, Spanish simulators

**Usage:**

```python
from kaiju_guardians.localization import TextExpander

expander = TextExpander()
result = expander.expand("Save", target_language="de")
print(result.expanded_text)  # "Speichern" (simulated)
print(result.expansion_ratio)  # 1.75
```

#### 3. FontManager

Manages font loading and language-specific font stacks.

**Location:** `src/kaiju_guardians/localization/font_manager.py`

**Key Features:**

- Font stack configuration per language
- CJK font support
- Script detection
- Font coverage reporting

**Usage:**

```python
from kaiju_guardians.localization import FontManager

font_manager = FontManager()
font_path = font_manager.get_font_for_language("ja")
font_stack = font_manager.get_font_stack("ja")
```

## String Keys and Catalog

### Key Format

String keys follow a slugified format with SHA1 hash suffix for uniqueness:

```
{slug}_{hash8}

Examples:
- start_game_7e2f8a1b
- press_enter_to_continue_3c4d5e6f
- welcome_player_1a2b3c4d
```

### Catalog Structure

The master catalog (`ui_catalog.json`) tracks all extractable strings:

```json
{
  "start_game_7e2f8a1b": {
    "text": "Start Game",
    "occurrences": 3,
    "files": [
      "src/kaiju_guardians/ui/menus/main_menu.py:45",
      "src/kaiju_guardians/ui/menus/pause_menu.py:22"
    ]
  }
}
```

### Translation Files

Per-language translation files (`{lang}/ui_strings.json`):

```json
{
  "start_game_7e2f8a1b": "Start Game",
  "settings_4a5b6c7d": "Settings",
  "welcome_player_1a2b3c4d": "Welcome, {name}!"
}
```

## Text Expansion Guidelines

Different languages require different amounts of space:

| Language      | Expansion Factor | Notes                                   |
| ------------- | ---------------- | --------------------------------------- |
| German (de)   | 1.25 - 1.40      | Compound words can be very long         |
| French (fr)   | 1.15 - 1.25      | Generally 15-25% longer                 |
| Spanish (es)  | 1.15 - 1.30      | Similar to French                       |
| Japanese (ja) | 0.60 - 0.80      | Shorter in characters, taller in height |

### Layout Design Recommendations

1. **Use flexible containers** - Avoid fixed-width text areas
2. **Test with German** - It has the largest expansion
3. **Allow wrapping** - Enable text wrapping for long strings
4. **Use abbreviations carefully** - May not translate well
5. **Reserve extra space** - Design for 140% of English length

## Font System

### Font Stacks

The system uses prioritized font stacks with fallbacks:

**Latin Languages:**

1. Roboto (Primary)
2. Inter (Fallback)
3. Open Sans (System fallback)

**Japanese:**

1. Noto Sans JP (Primary)
2. Noto Sans CJK JP (Fallback)
3. System CJK font

### Font Size Adjustments

CJK fonts require size adjustments for equivalent readability:

| Element | Latin Size | CJK Size     |
| ------- | ---------- | ------------ |
| Heading | 32px       | 37px (×1.15) |
| Body    | 18px       | 21px (×1.15) |
| Button  | 16px       | 18px (×1.15) |

## Scripts and Tools

### UI Text Extraction

Extract hardcoded strings from source code:

```bash
python scripts/localization/extract_ui_text.py
```

**Output:**

- Updates `assets/data/localization/ui_catalog.json`
- Reports new and removed strings

### Localization Audit

Run comprehensive localization readiness audit:

```bash
python scripts/localization/localization_audit.py
```

**Output:**

- Hardcoded string detection
- Layout flexibility analysis
- Font coverage report
- Readiness score

**Reports saved to:** `reports/localization/`

### Font Installation

Install required fonts:

```bash
# Install all fonts
python scripts/localization/install_fonts.py --all

# Install for specific language
python scripts/localization/install_fonts.py --language ja

# Verify installed fonts
python scripts/localization/install_fonts.py --verify
```

## Integration Guide

### Adding Localization to New UI

1. **Import the localization module:**

```python
from kaiju_guardians.localization import get_text
```

2. **Replace hardcoded strings:**

```python
# Before
self.button_text = "Start Game"

# After
self.button_text = get_text("start_game")
```

3. **Run extraction script:**

```bash
python scripts/localization/extract_ui_text.py
```

4. **Verify the string is cataloged:**
   Check `assets/data/localization/ui_catalog.json`

### Adding Interpolation

For dynamic content:

```python
# String with placeholder
get_text("welcome_message", player_name="Godzilla", level=5)

# In translation file:
# "welcome_message": "Welcome, {player_name}! You are level {level}."
```

### Adding Pluralization

For count-based strings:

```python
from kaiju_guardians.localization import get_plural

# Returns appropriate plural form
text = get_plural("item_count", count=5)
# "5 items" or "1 item" based on count
```

## Testing

### Unit Tests

Run localization tests:

```bash
pytest tests/unit/localization/ -v
```

### Layout Testing

Test UI with expanded text:

```python
from kaiju_guardians.localization import LayoutFlexibilityTester

tester = LayoutFlexibilityTester()
results = tester.test_all_strings(max_width=200)

for result in results:
    if not result.fits:
        print(f"Overflow: {result.key} at {result.expanded_width}px")
```

### Visual Testing

Manual testing checklist:

- [ ] Switch to each supported language
- [ ] Verify all UI elements render correctly
- [ ] Check for text truncation
- [ ] Verify button text fits
- [ ] Test menu navigation
- [ ] Check dialogue boxes

## Troubleshooting

### Common Issues

**Missing Translation:**

- Check key exists in translation file
- Verify language code is correct
- Run extraction script to sync catalog

**Font Not Rendering:**

- Verify font files are installed
- Check font configuration in `fonts.yaml`
- Run font verification script

**Layout Overflow:**

- Use `TextExpander` to test expansion
- Increase container width
- Consider shorter translations

### Debug Logging

Enable localization debug logging:

```python
import logging
logging.getLogger('kaiju_guardians.localization').setLevel(logging.DEBUG)
```

## Roadmap

### Phase 1: Foundation (Current) ✅

- [x] LocalizationManager implementation
- [x] UI text extraction script
- [x] Layout flexibility testing
- [x] Font manager infrastructure

### Phase 2: Integration (Week 23-24)

- [ ] Integrate LocalizationManager into UI system
- [ ] Replace hardcoded strings (81 identified)
- [ ] Add language selection to settings menu

### Phase 3: Translation (Week 25-26)

- [ ] Complete English string catalog
- [ ] Contract/crowdsource translations
- [ ] Implement translation workflow

### Phase 4: Polish (Week 27-28)

- [ ] Visual QA for all languages
- [ ] Fix layout issues
- [ ] Performance optimization

## References

- [CLDR Plural Rules](https://cldr.unicode.org/index/cldr-spec/plural-rules)
- [Unicode Technical Standard #35](https://unicode.org/reports/tr35/)
- [Google Noto Fonts](https://fonts.google.com/noto)
- [Text Expansion Guidelines](https://www.w3.org/International/articles/article-text-size)
