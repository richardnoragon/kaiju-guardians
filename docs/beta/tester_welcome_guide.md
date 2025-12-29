# 🎮 Kaiju Guardians Beta Tester Welcome Guide

**Version**: 1.0  
**Last Updated**: 2025-12-23  
**Document ID**: BETA-WELCOME-001

---

## 🌟 Welcome, Guardian!

Thank you for joining the Kaiju Guardians beta testing program! Your feedback is invaluable in helping us create an amazing gaming experience. This guide will help you get started quickly and effectively.

---

## 📋 Table of Contents

1. [What is Kaiju Guardians?](#what-is-kaiju-guardians)
2. [Beta Testing Scope](#beta-testing-scope)
3. [System Requirements](#system-requirements)
4. [Installation Instructions](#installation-instructions)
5. [First Launch Checklist](#first-launch-checklist)
6. [How to Report Bugs](#how-to-report-bugs)
7. [Beta Testing Do's and Don'ts](#beta-testing-dos-and-donts)
8. [Known Issues & Workarounds](#known-issues--workarounds)
9. [Accessibility Features](#accessibility-features)
10. [Frequently Asked Questions](#frequently-asked-questions)
11. [Support & Contact](#support--contact)

---

## 🦖 What is Kaiju Guardians?

Kaiju Guardians: Earth's Protectors is an action-adventure game where you control powerful kaiju heroes defending Earth from otherworldly threats. Battle through diverse zones, solve environmental puzzles, and team up with friends in co-op mode!

### Beta Content Includes

| Zone                | Status    | Description                        |
| ------------------- | --------- | ---------------------------------- |
| Temple of Titans    | ✅ Active | Ancient ruins with puzzle elements |
| Crystal Caverns     | ✅ Active | Underground crystal formations     |
| Suko's Tunnel Run   | ✅ Active | Fast-paced escape sequence         |
| Tutorial            | ✅ Active | Complete gameplay introduction     |
| Accessibility Demos | ✅ Active | Feature demonstrations             |

---

## 🎯 Beta Testing Scope

### What We're Testing

- **User Interface (UI)**: Menu navigation, settings panels, HUD elements
- **Tutorial Flow**: Onboarding experience and guidance clarity
- **Accessibility Features**: Colorblind modes, text scaling, motion reduction
- **Core Gameplay**: Combat, puzzles, and zone progression
- **Performance**: Frame rates, load times, and memory usage
- **Multiplayer (Limited)**: Local co-op functionality

### What's NOT Included in Beta

- Online multiplayer matchmaking
- Story mode (beyond first 3 zones)
- Final boss encounters
- Achievement system
- Cloud save synchronization
- In-game purchases (not planned)

---

## 💻 System Requirements

### Minimum Requirements

| Component     | Specification                                                |
| ------------- | ------------------------------------------------------------ |
| **OS**        | Windows 10 (64-bit), macOS 11+, Ubuntu 20.04+ (Debian-based) |
| **Processor** | Intel Core i5-4460 or AMD FX-6300                            |
| **Memory**    | 8 GB RAM                                                     |
| **Graphics**  | NVIDIA GTX 960 / AMD RX 470 (DirectX 12 capable)             |
| **Storage**   | 10 GB available space (20 GB recommended)                    |
| **Display**   | 1280×720 minimum resolution                                  |

### Recommended Requirements

| Component     | Specification                          |
| ------------- | -------------------------------------- |
| **OS**        | Windows 11, macOS 13+, Ubuntu 22.04+   |
| **Processor** | Intel Core i7-8700 or AMD Ryzen 5 3600 |
| **Memory**    | 16 GB RAM                              |
| **Graphics**  | NVIDIA RTX 2060 / AMD RX 5700          |
| **Storage**   | 20 GB SSD space                        |
| **Display**   | 1920×1080 or higher                    |

---

## 📥 Installation Instructions

### Windows Installation

1. **Download** the beta build from your beta portal link

   - File: `KaijuGuardians-Beta-[version]-windows-x64.zip`
   - Verify the file checksum matches the portal listing

2. **Extract** the ZIP file to your preferred location

   - Recommended: `C:\Games\KaijuGuardians\`
   - Avoid: Program Files, OneDrive folders, or paths with special characters

3. **Run** the game

   - Double-click `KaijuGuardians.exe`
   - If Windows Defender SmartScreen appears, click "More info" → "Run anyway"
   - This is normal for unsigned beta software

4. **First-run setup**
   - Accept the beta tester agreement
   - Configure initial settings (resolution, audio, accessibility)
   - Complete the optional system benchmark

### macOS Installation

1. **Download** `KaijuGuardians-Beta-[version]-macos.dmg`

2. **Mount** the DMG and drag to Applications folder

3. **Security override** (required for unsigned apps):

   ```bash
   # Open Terminal and run:
   xattr -cr /Applications/KaijuGuardians.app
   ```

4. **Launch** from Applications or Spotlight

5. **Grant permissions** when prompted for:
   - Input monitoring (controller support)
   - Accessibility (screen reader compatibility)

### Linux Installation

1. **Download** `KaijuGuardians-Beta-[version]-linux-x64.tar.gz`

2. **Extract** to your preferred location:

   ```bash
   tar -xzf KaijuGuardians-Beta-*.tar.gz -C ~/Games/
   ```

3. **Make executable**:

   ```bash
   chmod +x ~/Games/KaijuGuardians/KaijuGuardians
   ```

4. **Install dependencies** (if needed):

   ```bash
   # Ubuntu/Debian
   sudo apt install libsdl2-2.0-0 libopenal1
   ```

5. **Run** the game:
   ```bash
   ~/Games/KaijuGuardians/KaijuGuardians
   ```

### Running from Source (Advanced)

If you received a source distribution or developer access:

```powershell
# Windows PowerShell
cd C:\path\to\kaiju-guardians
& venv\Scripts\Activate.ps1
python -m kaiju_guardians --profile beta --windowed
```

```bash
# macOS / Linux
cd /path/to/kaiju-guardians
source venv/bin/activate
python -m kaiju_guardians --profile beta --windowed
```

---

## ✅ First Launch Checklist

Complete these steps during your first session to ensure everything is working:

### Step 1: Verify Installation (5 minutes)

- [ ] Game launches without errors
- [ ] Main menu displays correctly
- [ ] Audio plays (background music, UI sounds)
- [ ] Mouse/keyboard inputs respond

### Step 2: Configure Settings (5 minutes)

- [ ] Set preferred resolution and display mode
- [ ] Adjust audio levels (master, music, SFX)
- [ ] Review control bindings
- [ ] Enable any needed accessibility features

### Step 3: Complete Tutorial (15-20 minutes)

- [ ] Follow all tutorial prompts
- [ ] Practice basic combat moves
- [ ] Complete the puzzle introduction
- [ ] Test the feedback submission system

### Step 4: Explore Temple of Titans (30+ minutes)

- [ ] Enter the first zone
- [ ] Solve at least one puzzle
- [ ] Engage in combat encounters
- [ ] Note any issues or suggestions

### Step 5: Submit Initial Feedback (10 minutes)

- [ ] Use in-game feedback menu (Main Menu → Feedback)
- [ ] Rate your installation experience
- [ ] Report any issues encountered
- [ ] Share initial impressions

---

## 🐛 How to Report Bugs

### Using In-Game Feedback (Recommended)

1. Press **ESC** to open the pause menu
2. Select **"Report Issue"** or **"Give Feedback"**
3. Choose a category:

   - 🐛 **Bug Report**: Something isn't working
   - 🎨 **UI/UX Feedback**: Visual or usability issues
   - ♿ **Accessibility Issue**: Features not working correctly
   - 💡 **Feature Request**: Suggestions for improvement
   - 💬 **General Feedback**: Other comments

4. Fill out the form:

   - **Summary**: Brief description (required)
   - **Steps to Reproduce**: What you were doing
   - **Expected vs Actual**: What should have happened
   - **Severity**: How much it impacts gameplay
   - **Attachments**: Screenshots, logs (optional)

5. Click **Submit** - telemetry is automatically attached

### Bug Severity Guidelines

| Severity        | Description                             | Examples                                            |
| --------------- | --------------------------------------- | --------------------------------------------------- |
| 🔴 **Critical** | Game-breaking, crashes, data loss       | Crash to desktop, save corruption, infinite loading |
| 🟠 **High**     | Major feature broken, workaround exists | Quest won't complete, audio completely absent       |
| 🟡 **Medium**   | Feature impaired but usable             | Visual glitch, incorrect text, minor controls issue |
| 🟢 **Low**      | Cosmetic or minor inconvenience         | Typo, minor visual artifact, polish suggestion      |

### What Makes a Good Bug Report

✅ **Good Example:**

> "When entering Crystal Caverns from the east entrance while holding the Fire Shield, the game freezes for 5 seconds. This happened 3/3 times I tried. GPU usage spikes to 100% during the freeze. Running Windows 11, RTX 3070, latest drivers."

❌ **Not Helpful:**

> "Game is laggy sometimes."

### Providing Reproduction Steps

Please include:

1. **Starting state**: Where were you? What character/loadout?
2. **Actions taken**: Exactly what did you do, in order?
3. **Result**: What happened?
4. **Expected**: What should have happened?
5. **Frequency**: Every time? Sometimes? Once?

---

## ✅ Beta Testing Do's and Don'ts

### ✅ DO

- **Explore thoroughly** - Try every menu, button, and feature
- **Test edge cases** - What happens if you spam buttons? Close mid-save?
- **Use all accessibility features** - Even if you don't need them personally
- **Report everything** - No issue is too small to mention
- **Be specific** - Details help us fix issues faster
- **Try different hardware** - Test on multiple monitors, controllers
- **Take notes** - Keep track of issues as you play
- **Update regularly** - Install new builds when released
- **Communicate** - Join our Discord, respond to surveys

### ❌ DON'T

- **Don't share builds** - Beta builds are confidential
- **Don't livestream** - No public streaming during closed beta
- **Don't post screenshots publicly** - Keep beta content private
- **Don't expect polish** - Beta means unfinished content
- **Don't ignore updates** - Old builds may have fixed issues
- **Don't spam feedback** - One detailed report > many vague ones
- **Don't share login credentials** - Each tester has a unique ID
- **Don't modify game files** - Report issues with vanilla installation

### NDA Reminder

As a beta tester, you agreed to keep all beta content confidential. This includes:

- Screenshots, videos, and recordings
- Gameplay details and story content
- Bug reports and internal communications
- Build files and download links

Violations may result in removal from the beta program.

---

## ⚠️ Known Issues & Workarounds

Current known issues in the beta build. Check `docs/beta/known_issues.md` for the latest list.

### KI-001: Accessibility Toggle Warning

**Issue**: Enabling both high contrast and colorblind mode shows a warning banner.

**Workaround**: The warning is informational only. Both settings remain active and can be used together.

**Status**: Working as intended (warning helps users understand combined effects)

---

### KI-002: Story/Arcade Mode Placeholders

**Issue**: Story, Arcade, and Tutorial mode buttons show placeholder modals instead of loading content.

**Workaround**: Press ESC or click "Close" to dismiss. These modes are still in development.

**Status**: Expected behavior for this beta version

---

### KI-003: Temple of Titans Placeholder Assets

**Issue**: Some zone visuals are placeholder geometry, and ambient audio is missing.

**Workaround**: Focus on gameplay mechanics during testing. Note specific locations where art/audio is missing.

**Status**: Final assets in progress

---

### KI-004: Settings May Not Persist

**Issue**: Occasionally, settings reset to defaults on launch.

**Workaround**:

1. Ensure the game folder has write permissions
2. Check that `%APPDATA%\KaijuGuardians\` exists
3. Close the game via main menu (not Alt+F4)

**Status**: Under investigation

---

### KI-005: Controller Rumble Intensity

**Issue**: Controller vibration may be stronger than expected on some gamepads.

**Workaround**: Reduce vibration intensity in Settings → Controls → Vibration Strength

**Status**: Calibration update planned

---

## ♿ Accessibility Features

Kaiju Guardians includes comprehensive accessibility features. See the full [Accessibility Testing Guide](accessibility_testing_guide.md) for details.

### Quick Reference

| Feature                | Location                           | Description                                        |
| ---------------------- | ---------------------------------- | -------------------------------------------------- |
| **Colorblind Modes**   | Settings → Accessibility → Vision  | Protanopia, Deuteranopia, Tritanopia, Monochrome   |
| **High Contrast**      | Settings → Accessibility → Vision  | 4 variants: Dark, Light, Yellow/Black, Green/Black |
| **Text Scaling**       | Settings → Accessibility → Display | 100%, 125%, 150%, 200%                             |
| **Motion Reduction**   | Settings → Accessibility → Motion  | Reduces/disables screen shake, particles, flashes  |
| **Subtitles**          | Settings → Accessibility → Audio   | Size, background, speaker labels                   |
| **Input Remapping**    | Settings → Controls                | Fully rebindable keys and buttons                  |
| **Auto-Aim Assist**    | Settings → Gameplay                | Adjustable targeting assistance                    |
| **Difficulty Options** | Settings → Gameplay                | Enemy damage, timing windows, puzzle hints         |

### Enabling Features

1. From the **Main Menu**, select **Settings**
2. Navigate to the **Accessibility** tab
3. Toggle features on/off
4. Adjust intensity levels where available
5. Changes apply immediately (no restart needed)

---

## ❓ Frequently Asked Questions

### General Questions

**Q: How long is the beta testing period?**
A: The closed beta runs for approximately 6 weeks. You'll receive updates on timing via email and Discord.

**Q: Will my progress carry over to the full release?**
A: No. Beta saves are separate and will be wiped before launch to ensure a fair start for all players.

**Q: How often are builds updated?**
A: We aim for weekly updates, with hotfixes as needed for critical issues. Check your email and the beta portal for update notifications.

**Q: Can I stream the beta?**
A: No. Public streaming, recording for public upload, or sharing screenshots is not permitted during closed beta. Private recordings for bug reporting are allowed.

---

### Technical Questions

**Q: The game won't launch. What do I do?**
A: Try these steps in order:

1. Verify you extracted the full ZIP file
2. Run as Administrator (Windows)
3. Update your graphics drivers
4. Disable antivirus temporarily
5. Check the log file at `logs/kaiju_guardians.log`
6. Contact support with the log attached

**Q: My controller isn't detected.**
A:

1. Connect the controller before launching the game
2. Ensure drivers are installed (check Device Manager)
3. Try a different USB port
4. For Bluetooth, re-pair the controller
5. Check Settings → Controls → Controller Type

**Q: Performance is poor. How can I improve it?**
A:

1. Lower resolution in Settings → Display
2. Disable V-Sync if experiencing input lag
3. Reduce particle effects in Settings → Graphics
4. Close background applications
5. Update graphics drivers
6. Try windowed mode if fullscreen has issues

**Q: How do I take a screenshot for bug reports?**
A: Press **F12** in-game to capture a screenshot. Files are saved to `screenshots/` in the game folder. You can also use Windows (Win+Shift+S), macOS (Cmd+Shift+4), or your preferred screenshot tool.

---

### Feedback Questions

**Q: I submitted feedback but haven't heard back. Is that normal?**
A: Yes! We read every piece of feedback, but we can't respond to each one individually. Your input is being tracked and prioritized.

**Q: Can I update a previous bug report?**
A: Yes. Submit a new report with "UPDATE to previous report: [original summary]" in the title. Include any new information.

**Q: What happens to my feedback?**
A: All feedback is:

1. Collected and deduplicated
2. Categorized by type and severity
3. Prioritized by the development team
4. Tracked in our issue system
5. Addressed in future updates

**Q: Is my personal data collected?**
A: We collect:

- Hardware/software specs (for compatibility)
- Gameplay telemetry (anonymized)
- Feedback you submit
- Crash reports (with your consent)

We do NOT collect:

- Personal files or browsing history
- Payment information
- Data from other applications

See our Privacy Policy for full details.

---

## 📞 Support & Contact

### Beta Portal

**URL**: `beta.kaijuguardians.com`

Use the portal to:

- Download the latest builds
- View your tester profile
- Check for announcements
- Access additional resources

### Discord Community

**Invite Link**: [Provided in your welcome email]

Channels:

- `#beta-announcements` - Official updates (read-only)
- `#beta-general` - General discussion
- `#beta-bug-reports` - Quick bug discussion
- `#beta-feedback` - Feature discussions
- `#beta-support` - Technical help from community

**Hours**: Moderated 12 hours/day (9 AM - 9 PM UTC)

### Email Support

| Topic             | Email                              | Response Time |
| ----------------- | ---------------------------------- | ------------- |
| Technical Issues  | `beta-support@kaijuguardians.com`  | 24-48 hours   |
| Account/Access    | `beta-access@kaijuguardians.com`   | 24-48 hours   |
| Accessibility     | `accessibility@kaijuguardians.com` | 24-48 hours   |
| Localization      | `localization@kaijuguardians.com`  | 48-72 hours   |
| General Inquiries | `qa@kaijuguardians.com`            | 48-72 hours   |

### Escalation for Critical Issues

If you encounter a **critical issue** (crash, data loss, security concern):

1. Submit an in-game bug report marked as **Critical**
2. Email `beta-support@kaijuguardians.com` with subject: `[CRITICAL] Brief description`
3. Post in `#beta-support` on Discord with `@Moderator` tag

---

## 📅 Beta Testing Schedule

| Milestone       | Date   | Description                      |
| --------------- | ------ | -------------------------------- |
| Beta Launch     | Week 1 | Initial build release            |
| First Update    | Week 2 | Bug fixes, improvements          |
| Mid-Beta Survey | Week 3 | Comprehensive feedback survey    |
| Major Update    | Week 4 | New content, major fixes         |
| Final Build     | Week 5 | Release candidate                |
| Beta Conclusion | Week 6 | Final surveys, thank you rewards |

---

## 🎁 Beta Tester Rewards

As a thank you for your participation, active beta testers will receive:

- **Exclusive in-game title**: "Beta Guardian"
- **Unique cosmetic item**: Available at full launch
- **Credits recognition**: Listed in game credits (optional)
- **Early access**: Priority access to future betas

_Rewards require minimum participation: submitting at least 3 feedback reports and completing the mid-beta survey._

---

## 📄 Document Information

| Field            | Value            |
| ---------------- | ---------------- |
| **Document ID**  | BETA-WELCOME-001 |
| **Version**      | 1.0              |
| **Created**      | 2025-12-23       |
| **Last Updated** | 2025-12-23       |
| **Author**       | QA Team          |
| **Status**       | Active           |
| **Review Cycle** | Weekly           |

---

_Thank you for being part of Kaiju Guardians! Your feedback helps us build a better game for everyone._

**Happy Testing, Guardian! 🦖⚔️**
