# User Journey Maps: Kaiju Guardians

**Document**: User Journey Map Templates & Analysis  
**Version**: 1.0.0  
**Date**: December 22, 2025  
**Status**: Template Ready - Awaiting Validation  
**Format**: Markdown (for Miro/FigJam export)

---

## 📋 Overview

This document contains user journey maps for the four primary user flows identified in the UX/UI Beta Testing Readiness Plan. Each map outlines the stages, touchpoints, user thoughts/feelings, pain points, and opportunities for improvement.

---

## 🎮 Journey 1: First-Time Player Experience (FTUE)

### User Persona

- **Name**: Alex (Age 10)
- **Experience Level**: Casual gamer
- **Device**: Windows PC, keyboard + controller available
- **Goal**: Start playing quickly and have fun

### Journey Stages

```
┌─────────────┬──────────────┬──────────────┬──────────────┬──────────────┐
│   DISCOVER  │   INSTALL    │  FIRST LOAD  │   TUTORIAL   │  FIRST GAME  │
│             │              │              │              │              │
│ See game    │ Download &   │ Launch game  │ Learn        │ Start first  │
│ promo       │ install      │ first time   │ controls     │ real level   │
└─────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
```

### Detailed Map

| Stage              | User Action              | System Response    | User Thought          | Emotion      | Pain Points           | Opportunities        |
| ------------------ | ------------------------ | ------------------ | --------------------- | ------------ | --------------------- | -------------------- |
| **Discover**       | Sees game on beta portal | N/A                | "This looks fun!"     | 😊 Excited   | None                  | Clear screenshots    |
| **Install**        | Downloads beta build     | Installer runs     | "Hope this works"     | 😐 Neutral   | Download size unclear | Progress indicator   |
| **First Load**     | Double-clicks game       | Main menu appears  | "Cool music!"         | 😊 Excited   | Load time unknown     | Loading screen tips  |
| **Main Menu**      | Views options            | 5 buttons shown    | "What should I pick?" | 🤔 Uncertain | No guidance           | Highlight "Tutorial" |
| **Tutorial Start** | Clicks Tutorial          | Tutorial loads     | "Let's learn!"        | 😊 Eager     | **NOT IMPLEMENTED**   | Complete tutorial    |
| **Tutorial Play**  | Follows prompts          | Step-by-step guide | "I get it now"        | 😊 Confident | N/A                   | Progress indicator   |
| **Tutorial End**   | Completes tutorial       | Return to menu     | "Ready to play!"      | 😊 Excited   | No celebration        | Victory animation    |
| **First Level**    | Starts Story Mode        | Zone 1 loads       | "Here we go!"         | 😊 Thrilled  | N/A                   | Recap controls       |

### Current Implementation Status

| Step       | Component          | Status       | Gap                        |
| ---------- | ------------------ | ------------ | -------------------------- |
| Main Menu  | `MainMenu`         | ✅ Complete  | Missing tutorial highlight |
| Tutorial   | `TutorialSequence` | ⚠️ Partial   | Content not implemented    |
| Settings   | `SettingsMenu`     | ✅ Complete  | Overwhelming for new users |
| Story Mode | Loader stub        | ⚠️ Stub only | Hand-off not complete      |

### Metrics to Track

- Time from launch to tutorial start
- Tutorial completion rate
- Tutorial completion time (target: ≤5 minutes)
- Settings accessed before first game (binary)

---

## 🔄 Journey 2: Returning Player Re-engagement

### User Persona

- **Name**: Jordan (Age 14)
- **Experience Level**: Played before, returning after 1 week
- **Device**: Windows PC, controller preferred
- **Goal**: Continue progress, see what's new

### Journey Stages

```
┌─────────────┬──────────────┬──────────────┬──────────────┬──────────────┐
│  REMEMBER   │    LOAD      │   RESUME     │   ADJUST     │    PLAY      │
│             │              │              │              │              │
│ Recall game │ Launch app   │ Continue     │ Tweak        │ Enjoy        │
│ exists      │              │ saved game   │ settings     │ gameplay     │
└─────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
```

### Detailed Map

| Stage        | User Action    | System Response    | User Thought           | Emotion      | Pain Points              | Opportunities            |
| ------------ | -------------- | ------------------ | ---------------------- | ------------ | ------------------------ | ------------------------ |
| **Remember** | Sees game icon | N/A                | "Want to play again"   | 😊 Nostalgic | Forgot controls          | "Last played" info       |
| **Load**     | Launches game  | Main menu          | "Same as before"       | 😐 Neutral   | No "what's new"          | Changelog popup          |
| **Resume**   | Looks for save | No continue button | "Where's my progress?" | 😟 Confused  | **Continue not visible** | "Continue" button        |
| **Menu Nav** | Clicks Story   | Character select   | "Oh, right"            | 😐 Neutral   | Extra click needed       | Auto-continue option     |
| **Settings** | Opens settings | Same layout        | "Need to check audio"  | 😐 Neutral   | Remembers last values    | "Changed" indicator      |
| **Play**     | Starts zone    | Gameplay resumes   | "Back in action!"      | 😊 Engaged   | May forget combos        | Quick controls reference |

### Current Implementation Gaps

| Feature                   | Status             | Priority        |
| ------------------------- | ------------------ | --------------- |
| Continue game button      | ❌ Not implemented | High            |
| Last played timestamp     | ❌ Not implemented | Medium          |
| "What's new" notification | ❌ Not implemented | Low (post-beta) |
| Quick controls reference  | ❌ Not implemented | Medium          |

### Metrics to Track

- Day 7 return rate (target: ≥50%)
- Time from launch to gameplay
- Settings accessed on return session

---

## 👥 Journey 3: Co-op Session Initiation

### User Personas

- **Player 1**: Sam (Age 12) - Host
- **Player 2**: Riley (Age 11) - Joining friend
- **Goal**: Play together locally

### Journey Stages

```
┌─────────────┬──────────────┬──────────────┬──────────────┬──────────────┐
│   DECIDE    │    START     │   P2 JOIN    │   SELECT     │    PLAY      │
│             │              │              │              │              │
│ Want to     │ Host starts  │ Second       │ Choose       │ Play         │
│ play co-op  │ co-op mode   │ player joins │ characters   │ together     │
└─────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
```

### Detailed Map

| Stage                | User Action       | System Response   | User Thought      | Emotion      | Pain Points           | Opportunities      |
| -------------------- | ----------------- | ----------------- | ----------------- | ------------ | --------------------- | ------------------ |
| **Decide**           | Agree to play     | N/A               | "Let's team up!"  | 😊 Excited   | None                  | N/A                |
| **Main Menu**        | P1 navigates      | Menu shown        | "Where's co-op?"  | 🤔 Confused  | **Mode unclear**      | "Co-op" button     |
| **Mode Select**      | Clicks Story      | Character select? | "Is Riley added?" | 😟 Uncertain | **No P2 join prompt** | Add P2 prompt      |
| **P2 Join**          | P2 presses button | P2 indicator      | "I'm in!"         | 😊 Happy     | Unclear which input   | Controller icons   |
| **Character Select** | Both choose       | Side-by-side view | "I want Godzilla" | 😊 Engaged   | Selection conflict?   | Clear turn-taking  |
| **Zone Select**      | Agree on zone     | Zone loads        | "Let's go!"       | 😊 Thrilled  | N/A                   | N/A                |
| **Gameplay**         | Play together     | Split/shared view | "Teamwork!"       | 😊 Joyful    | Who has camera?       | Clear camera rules |

### Current Implementation Status

| Feature                    | Status             | Priority |
| -------------------------- | ------------------ | -------- |
| Co-op mode button          | ⚠️ Stub exists     | High     |
| P2 join detection          | ❌ Not implemented | High     |
| Character selection (2P)   | ❌ Not implemented | High     |
| Co-op HUD (partner status) | ❌ Not implemented | High     |
| Camera system (co-op)      | ❌ Not implemented | High     |

### Metrics to Track

- Co-op session initiation success rate (target: ≥80%)
- Time from menu to co-op gameplay
- P2 join error rate

---

## ⭐ Journey 4: Character Progression Discovery

### User Persona

- **Name**: Casey (Age 13)
- **Experience Level**: Intermediate, played several levels
- **Goal**: Unlock new abilities, get stronger

### Journey Stages

```
┌─────────────┬──────────────┬──────────────┬──────────────┬──────────────┐
│  NOTICE     │   ACCESS     │   BROWSE     │   UNLOCK     │    TRY       │
│             │              │              │              │              │
│ See "Level  │ Find         │ View skill   │ Spend points │ Use new      │
│ Up!" popup  │ upgrade menu │ tree         │ to unlock    │ ability      │
└─────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
```

### Detailed Map

| Stage       | User Action        | System Response      | User Thought          | Emotion      | Pain Points                | Opportunities       |
| ----------- | ------------------ | -------------------- | --------------------- | ------------ | -------------------------- | ------------------- |
| **Notice**  | Sees level up      | Notification appears | "I leveled up!"       | 😊 Excited   | **No notification system** | Add level up popup  |
| **Access**  | Looks for upgrades | Pause menu?          | "Where do I upgrade?" | 🤔 Confused  | **No skill menu**          | Add "Skills" button |
| **Browse**  | Views skill tree   | Tree layout          | "So many options!"    | 😊 Curious   | Visual overwhelm           | Group by type       |
| **Compare** | Reads descriptions | Skill details        | "Which is best?"      | 🤔 Thinking  | Dense text                 | Simplified stats    |
| **Unlock**  | Selects skill      | Unlock animation     | "Got it!"             | 😊 Satisfied | No undo                    | Confirm dialog      |
| **Try**     | Uses in combat     | Ability activates    | "That's cool!"        | 😊 Thrilled  | Forget how to use          | Tutorial prompt     |

### Current Implementation Status

| Feature                  | Status                               | Priority |
| ------------------------ | ------------------------------------ | -------- |
| Progression system       | 📁 Exists at `gameplay/progression/` | Needs UI |
| Skill/upgrade menu       | ❌ Not implemented                   | Medium   |
| Level up notification    | ❌ Not implemented                   | Medium   |
| Ability tutorial prompts | ❌ Not implemented                   | Low      |

### Metrics to Track

- Time from level up to skill unlock
- Skills unlocked per session
- Skill experimentation rate (unlocks that get used)

---

## 📊 Journey Map Validation Checklist

### Validation Requirements (10+ external users)

- [ ] FTUE journey tested with 5+ first-time players
- [ ] Returning player journey tested with 3+ returning users
- [ ] Co-op journey tested with 3+ pairs of players
- [ ] Progression discovery tested with 3+ experienced players

### Validation Status

| Journey               | Internal Test | External Test | Status                    |
| --------------------- | ------------- | ------------- | ------------------------- |
| FTUE                  | ⏳ Pending    | ⏳ Pending    | Awaiting tutorial         |
| Returning Player      | ⏳ Pending    | ⏳ Pending    | Awaiting continue feature |
| Co-op Session         | ⏳ Pending    | ⏳ Pending    | Awaiting co-op UI         |
| Character Progression | ⏳ Pending    | ⏳ Pending    | Awaiting skill menu       |

---

## 🔄 Export Instructions

### To Miro

1. Copy markdown table content
2. Use "Paste as table" in Miro
3. Add journey stage icons manually
4. Connect with flow arrows

### To FigJam

1. Use Markdown import plugin
2. Apply journey map template
3. Add sticky notes for pain points
4. Color-code by emotion

---

**Document Status**: Template Complete  
**Last Updated**: December 22, 2025 @ 11:00 UTC  
**Owner**: UX/UI Team  
**Next Review**: After tutorial implementation
