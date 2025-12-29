# 📋 Beta Feedback Templates

**Version**: 1.0  
**Last Updated**: 2025-12-23  
**Document ID**: BETA-FEEDBACK-001

---

## 📑 Table of Contents

1. [How to Use These Templates](#how-to-use-these-templates)
2. [Bug Report Template](#bug-report-template)
3. [UX/UI Feedback Template](#uxui-feedback-template)
4. [Accessibility Issue Template](#accessibility-issue-template)
5. [Feature Request Template](#feature-request-template)
6. [General Impressions Template](#general-impressions-template)
7. [Session Summary Template](#session-summary-template)
8. [Severity & Priority Definitions](#severity--priority-definitions)
9. [Quick Reference Cards](#quick-reference-cards)

---

## 🎯 How to Use These Templates

### In-Game Feedback

1. Press **ESC** → Select **"Report Issue"** or **"Give Feedback"**
2. Choose the appropriate category
3. The in-game form follows these templates automatically
4. Telemetry data is attached automatically

### External Feedback (Web/Email)

1. Copy the appropriate template below
2. Fill in all required fields (marked with \*)
3. Submit via:
   - **Web**: `beta.kaijuguardians.com/feedback`
   - **Email**: `beta-feedback@kaijuguardians.com`
   - **Discord**: `#beta-feedback` (quick issues only)

### Best Practices

- ✅ One issue per report (don't combine multiple bugs)
- ✅ Be specific with steps to reproduce
- ✅ Include screenshots when relevant
- ✅ Rate severity honestly
- ✅ Check known issues before reporting

---

## 🐛 Bug Report Template

Use this template for technical issues, glitches, crashes, or incorrect behavior.

```markdown
## Bug Report

### Basic Information

- **Report Date**: [YYYY-MM-DD]
- **Build Version**: [e.g., 0.9.0-beta.1]
- **Platform**: [Windows 11 / macOS 13 / Ubuntu 22.04]
- **Tester ID**: [Your beta tester ID]

### Bug Summary\*

[One sentence describing the bug]

### Severity\*

- [ ] 🔴 Critical (Crash, data loss, game-breaking)
- [ ] 🟠 High (Major feature broken, blocks progress)
- [ ] 🟡 Medium (Feature impaired but usable)
- [ ] 🟢 Low (Cosmetic, minor inconvenience)

### Category\*

- [ ] Crash / Freeze
- [ ] Performance (FPS, loading)
- [ ] Gameplay (combat, puzzles, progression)
- [ ] UI / Menus
- [ ] Audio
- [ ] Visual / Graphics
- [ ] Save / Load
- [ ] Multiplayer
- [ ] Other: **\_\_\_**

### Steps to Reproduce\*

1. [First step]
2. [Second step]
3. [Third step]
4. [Bug occurs]

### Expected Behavior\*

[What should have happened]

### Actual Behavior\*

[What actually happened]

### Frequency

- [ ] Every time (100%)
- [ ] Often (50-99%)
- [ ] Sometimes (10-49%)
- [ ] Rarely (<10%)
- [ ] Only once

### Environment Details

- **Resolution**: [e.g., 1920x1080]
- **Display Mode**: [Fullscreen / Windowed / Borderless]
- **Graphics Settings**: [Low / Medium / High / Custom]
- **Controller**: [None / Xbox / PlayStation / Other: ___]
- **Accessibility Features Enabled**: [List any]

### System Specifications

- **CPU**: [e.g., Intel i7-10700K]
- **GPU**: [e.g., NVIDIA RTX 3070]
- **RAM**: [e.g., 16 GB]
- **Storage**: [HDD / SSD / NVMe]
- **OS Version**: [e.g., Windows 11 22H2]
- **GPU Driver Version**: [e.g., 537.42]

### Attachments

- [ ] Screenshot(s)
- [ ] Video recording
- [ ] Log file (logs/kaiju_guardians.log)
- [ ] Save file
- [ ] Crash dump

### Additional Notes

[Any other relevant information]
```

---

## 🎨 UX/UI Feedback Template

Use this template for design, usability, layout, and user experience feedback.

```markdown
## UX/UI Feedback

### Basic Information

- **Report Date**: [YYYY-MM-DD]
- **Build Version**: [e.g., 0.9.0-beta.1]
- **Tester ID**: [Your beta tester ID]

### Feedback Summary\*

[One sentence describing your feedback]

### Feedback Type\*

- [ ] 🧭 Navigation (hard to find something)
- [ ] 📖 Clarity (confusing or unclear)
- [ ] 🎨 Visual Design (appearance, layout)
- [ ] ⚡ Responsiveness (feels slow, unresponsive)
- [ ] 🔄 Consistency (doesn't match other parts)
- [ ] 📱 Accessibility (related to a11y features)
- [ ] 💡 Suggestion (improvement idea)

### Area of Game\*

- [ ] Main Menu
- [ ] Settings Menu
- [ ] HUD (in-game display)
- [ ] Pause Menu
- [ ] Inventory / Equipment
- [ ] Map / Objectives
- [ ] Dialogue / Subtitles
- [ ] Tutorial
- [ ] Loading Screens
- [ ] Other: **\_\_\_**

### Detailed Description\*

[Explain the issue or suggestion in detail]

### Current Experience

[Describe what happens now]

### Desired Experience

[Describe what you think should happen]

### Impact on Gameplay\*

- [ ] Major (significantly affects enjoyment/usability)
- [ ] Moderate (noticeable but manageable)
- [ ] Minor (small improvement opportunity)

### User Context

- **Gaming Experience Level**: [Beginner / Intermediate / Experienced]
- **Play Style**: [Casual / Completionist / Speedrunner / Explorer]
- **Session Length**: [Short <1hr / Medium 1-3hr / Long 3+hr]
- **Input Method**: [Keyboard/Mouse / Controller / Both]

### Comparison (Optional)

[Does another game handle this better? How?]

### Attachments

- [ ] Screenshot with annotation
- [ ] Before/after mockup
- [ ] Video recording

### Additional Notes

[Any other relevant information]
```

---

## ♿ Accessibility Issue Template

Use this template for issues specifically related to accessibility features.

```markdown
## Accessibility Issue Report

### Basic Information

- **Report Date**: [YYYY-MM-DD]
- **Build Version**: [e.g., 0.9.0-beta.1]
- **Tester ID**: [Your beta tester ID]

### Issue Summary\*

[One sentence describing the accessibility issue]

### Accessibility Category\*

- [ ] 👁️ Vision (colorblind, contrast, text size)
- [ ] 👂 Audio (subtitles, sound cues, volume)
- [ ] 🖐️ Motor (input, timing, controls)
- [ ] 🧠 Cognitive (difficulty, hints, clarity)
- [ ] 🖥️ Screen Reader
- [ ] 🔄 Multiple Categories

### Severity\*

- [ ] 🔴 Critical (Feature completely unusable)
- [ ] 🟠 High (Major barrier, limited workaround)
- [ ] 🟡 Medium (Partial functionality)
- [ ] 🟢 Low (Minor improvement needed)

### Accessibility Settings When Issue Occurred\*

| Setting          | Value                                                       |
| ---------------- | ----------------------------------------------------------- |
| Colorblind Mode  | [Off / Protanopia / Deuteranopia / Tritanopia / Monochrome] |
| High Contrast    | [Off / Dark / Light / Yellow-Black / Green-Black]           |
| Text Scale       | [100% / 125% / 150% / 200%]                                 |
| Motion Reduction | [Off / Reduced / Minimal]                                   |
| Subtitles        | [Off / On]                                                  |
| Screen Reader    | [None / NVDA / JAWS / VoiceOver / Orca]                     |
| Other Settings   | [List any other relevant settings]                          |

### Location in Game\*

[Where does this issue occur? Be specific]

### Description of Issue\*

[Detailed explanation of the accessibility barrier]

### Expected Behavior

[What should happen for this to be accessible]

### Impact on Usability\*

[How does this affect your ability to play?]

- [ ] Cannot play this section at all
- [ ] Can play with significant difficulty
- [ ] Requires workaround
- [ ] Minor inconvenience

### Assistive Technology Used (if any)

- **Screen Reader**: [Name and version]
- **Magnification Software**: [Name and version]
- **Alternative Input Device**: [Description]
- **Other**: [Describe]

### WCAG Reference (if known)

[e.g., WCAG 2.1 Level A, Success Criterion 1.4.3]

### Workaround (if any)

[Describe how you worked around the issue]

### Attachments

- [ ] Screenshot
- [ ] Screen recording
- [ ] Audio recording (for screen reader issues)

### Personal Context (Optional)

[Any information about your accessibility needs that helps understand the issue]

### Additional Notes

[Any other relevant information]
```

---

## 💡 Feature Request Template

Use this template to suggest new features or improvements.

```markdown
## Feature Request

### Basic Information

- **Request Date**: [YYYY-MM-DD]
- **Build Version**: [e.g., 0.9.0-beta.1]
- **Tester ID**: [Your beta tester ID]

### Feature Summary\*

[One sentence describing the feature]

### Feature Category\*

- [ ] 🎮 Gameplay Mechanics
- [ ] 🎨 UI/UX Improvement
- [ ] ♿ Accessibility
- [ ] ⚙️ Settings / Options
- [ ] 🎵 Audio
- [ ] 🖼️ Graphics / Visual
- [ ] 🤝 Multiplayer / Social
- [ ] 💾 Save / Profile
- [ ] 📊 Stats / Achievements
- [ ] Other: **\_\_\_**

### Priority Level (Your Opinion)\*

- [ ] 🔴 Essential (Game feels incomplete without it)
- [ ] 🟠 Important (Would significantly improve experience)
- [ ] 🟡 Nice to Have (Would be a welcome addition)
- [ ] 🟢 Optional (Interesting but not necessary)

### Detailed Description\*

[Explain the feature in detail]

### Problem This Solves

[What issue or need does this address?]

### Proposed Implementation

[How do you envision this working?]

### User Stories

[As a [type of player], I want [feature] so that [benefit]]

Example:

- As a **casual player**, I want **a quest log** so that **I can remember what to do when I return after a break**

### Similar Features in Other Games (Optional)

[Are there examples in other games that do this well?]

### Potential Downsides

[Any concerns about implementing this?]

### Additional Notes

[Any other relevant information]
```

---

## 💬 General Impressions Template

Use this template for overall feedback, feelings about the game, or mixed feedback.

```markdown
## General Impressions

### Basic Information

- **Date**: [YYYY-MM-DD]
- **Build Version**: [e.g., 0.9.0-beta.1]
- **Tester ID**: [Your beta tester ID]
- **Total Play Time**: [Hours played in beta]

### Overall Rating\*

Rate your overall experience (1-10): [___]

### Sentiment\*

- [ ] 😍 Loved it
- [ ] 🙂 Liked it
- [ ] 😐 Neutral
- [ ] 😕 Had issues
- [ ] 😞 Disappointed

### What I Enjoyed Most\*

[List 3-5 things you liked]

1.
2.
3.

### What Could Be Improved\*

[List 3-5 things that need work]

1.
2.
3.

### Most Memorable Moment

[Describe a standout experience, positive or negative]

### Areas Experienced

Check all that you played:

- [ ] Tutorial
- [ ] Temple of Titans
- [ ] Crystal Caverns
- [ ] Suko's Tunnel Run
- [ ] Main Menu Navigation
- [ ] Settings Customization
- [ ] Accessibility Features
- [ ] Co-op Multiplayer

### Comparison to Expectations

- [ ] Exceeded expectations
- [ ] Met expectations
- [ ] Below expectations

### Would You Recommend? (1-10)

Net Promoter Score: [___]
(1 = Definitely not, 10 = Definitely yes)

### Target Audience Fit

Do you think the game is appropriate for ages 8-15?

- [ ] Yes, very appropriate
- [ ] Mostly appropriate
- [ ] Some concerns
- [ ] Not appropriate

If concerns, please explain: [___]

### Likelihood to Play at Launch

- [ ] Day 1 purchase
- [ ] Will wait for reviews
- [ ] Maybe later
- [ ] Unlikely

### Free-Form Feedback\*

[Share any additional thoughts, feelings, or suggestions]

### Testimonial (Optional)

May we use a quote from your feedback in marketing materials?

- [ ] Yes
- [ ] No

If yes, please provide a brief quote:
[Your quote here]
```

---

## 📊 Session Summary Template

Use this template at the end of each play session to capture your experience.

```markdown
## Session Summary

### Session Information

- **Date**: [YYYY-MM-DD]
- **Start Time**: [HH:MM]
- **End Time**: [HH:MM]
- **Duration**: [X hours Y minutes]
- **Build Version**: [e.g., 0.9.0-beta.1]
- **Tester ID**: [Your beta tester ID]

### Session Goals

What did you plan to test this session?

1.
2.
3.

### Goals Completed

- [ ] Goal 1: [Status/Notes]
- [ ] Goal 2: [Status/Notes]
- [ ] Goal 3: [Status/Notes]

### Bugs Found This Session

| ID  | Summary | Severity | Reported? |
| --- | ------- | -------- | --------- |
| 1   |         |          | [ ]       |
| 2   |         |          | [ ]       |
| 3   |         |          | [ ]       |

### Feedback Submitted This Session

| Type | Summary | Submitted? |
| ---- | ------- | ---------- |
|      |         | [ ]        |
|      |         | [ ]        |

### Performance Observations

- **FPS**: [Stable / Occasional drops / Frequent issues]
- **Loading Times**: [Fast / Acceptable / Slow]
- **Crashes**: [None / Once / Multiple]

### Session Rating (1-10)

- **Fun Factor**: [___]
- **Stability**: [___]
- **UI/UX**: [___]

### Top Highlights

[What went well this session?]

### Top Frustrations

[What caused frustration this session?]

### Questions for Developers

[Anything you want clarified?]

### Plans for Next Session

[What will you test next?]

### Additional Notes

[Any other observations]
```

---

## 📋 Severity & Priority Definitions

### Severity Levels

| Level        | Icon | Definition                                                  | Examples                                                              |
| ------------ | ---- | ----------------------------------------------------------- | --------------------------------------------------------------------- |
| **Critical** | 🔴   | Game-breaking, crashes, data loss, security issues          | Crash to desktop, save corruption, infinite loading screen            |
| **High**     | 🟠   | Major feature broken, significant impact, workaround exists | Quest doesn't complete, audio completely missing, major visual glitch |
| **Medium**   | 🟡   | Feature partially works, moderate impact                    | Minor visual bug, incorrect text, suboptimal performance              |
| **Low**      | 🟢   | Cosmetic or minor, polish-level issues                      | Typo, minor visual artifact, suggestion for improvement               |

### Priority Levels

| Priority | Definition                   | Typical Response       |
| -------- | ---------------------------- | ---------------------- |
| **P0**   | Must fix before beta release | Same-day review        |
| **P1**   | Must fix during beta         | Within 1 week          |
| **P2**   | Should fix before launch     | Within beta period     |
| **P3**   | Nice to fix                  | Post-launch or backlog |
| **P4**   | Consider for future          | Backlog                |

---

## 🎴 Quick Reference Cards

### Bug Report Quick Card

```
SUMMARY: [One sentence]
SEVERITY: 🔴 Critical / 🟠 High / 🟡 Medium / 🟢 Low
STEPS: 1... 2... 3...
EXPECTED: [What should happen]
ACTUAL: [What happened]
FREQUENCY: Always / Often / Sometimes / Rare
```

### UX Feedback Quick Card

```
WHAT: [Element or feature]
WHERE: [Location in game]
ISSUE: [What's wrong or could be better]
SUGGESTION: [Your recommendation]
IMPACT: Major / Moderate / Minor
```

### Accessibility Quick Card

```
FEATURE: [Which accessibility feature]
SETTING: [Current settings]
BARRIER: [What prevents access]
IMPACT: Can't play / Difficult / Inconvenient
```

---

## 📤 Submission Channels

| Channel        | Best For                        | Response Time        |
| -------------- | ------------------------------- | -------------------- |
| **In-Game**    | All feedback types              | Automatic collection |
| **Web Portal** | Detailed reports                | 24-48 hours          |
| **Email**      | Complex issues with attachments | 24-48 hours          |
| **Discord**    | Quick questions, clarifications | Community-based      |

### Email Addresses

- General: `beta-feedback@kaijuguardians.com`
- Bugs: `beta-bugs@kaijuguardians.com`
- Accessibility: `accessibility@kaijuguardians.com`
- Urgent: `beta-support@kaijuguardians.com`

---

## 📄 Document Information

| Field            | Value                             |
| ---------------- | --------------------------------- |
| **Document ID**  | BETA-FEEDBACK-001                 |
| **Version**      | 1.0                               |
| **Created**      | 2025-12-23                        |
| **Last Updated** | 2025-12-23                        |
| **Author**       | Community Manager / UX Researcher |
| **Status**       | Active                            |

---

_Thank you for taking the time to provide detailed feedback. Your input directly shapes the future of Kaiju Guardians!_

**Happy Testing! 🦖📝**
