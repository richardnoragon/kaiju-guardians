# Memory Bank Instructions

## Overview

The **Memory Bank** is a documentation system designed to maintain persistent context across development sessions. It provides AI assistants and developers with a comprehensive understanding of the project's current state, architecture, conventions, and ongoing work.

### Purpose

- **Persistent Context**: Maintain project knowledge between sessions
- **Decision Recording**: Document architectural decisions and reasoning
- **Progress Tracking**: Track completed, in-progress, and upcoming tasks
- **Onboarding**: Help new team members understand the project quickly
- **Communication**: Share project state across different tools and team members

---

## Memory Bank Structure

The Memory Bank is located at `.kilocode/rules/memory-bank/` and consists of the following files:

### Core Files

| File | Purpose | Update Frequency |
|------|---------|------------------|
| `activeContext.md` | Current sprint, active work, blockers | Per session |
| `context.md` | Project overview, architecture, development state | Weekly |
| `progress.md` | Task completion status, milestones, metrics | Per milestone |
| `projectbrief.md` | High-level project overview and goals | Per release |
| `brief.md` | Concise project summary for quick reference | Per release |
| `systemPatterns.md` | Coding conventions, architecture patterns, standards | Per major change |

---

## File Descriptions

### 1. Active Context (`activeContext.md`)

The most frequently updated file. Contains information about the current development session.

**Sections:**
- **Current Sprint**: What's being worked on now
- **What's Being Worked On**: Specific tasks and their status
- **Open Files (VS Code)**: Currently open files for quick reference
- **Recent Development Activity**: Recent changes and progress
- **Known Issues & Blockers**: Current blockers and known problems
- **Technical Context**: Active dependencies, testing setup
- **Key Files to Know**: Important source, test, and documentation files
- **Notes for Next Session**: Action items for continuing work

**Update Triggers:**
- Start of new development session
- When switching tasks or features
- When blockers are encountered or resolved
- End of session before stopping work

### 2. Project Context (`context.md`)

Provides broader context about the project including completed work and architecture.

**Sections:**
- **Current Development State**: Overview of what's been done and what's in progress
- **Architecture Overview**: Core systems and their relationships
- **Key Directories**: Project structure overview
- **Code Quality Standards**: Formatting, linting, testing requirements
- **Git Workflow**: Branching and commit conventions

**Update Triggers:**
- When new core systems are implemented
- When directory structure changes
- When coding standards are updated
- Weekly review and refresh

### 3. Progress Tracking (`progress.md`)

Detailed task and milestone tracking.

**Sections:**
- **Task Completion Status**: Table of all tasks with status and dates
- **Milestones**: Phase-based milestone tracking with checkboxes
- **Sprint History**: Historical record of completed sprints
- **Metrics**: Code quality, performance, and project health metrics
- **Recent Achievements**: Notable accomplishments
- **Next Steps**: Upcoming priorities

**Update Triggers:**
- When tasks are completed
- When milestones are reached
- When new sprints start
- When metrics change significantly

### 4. Project Brief (`projectbrief.md`)

High-level project information for stakeholders.

**Sections:**
- **About the Game**: Core concept and features
- **Characters**: Playable characters and their abilities
- **Zones**: Game zones and environments
- **Technology Stack**: Core technologies and architecture patterns
- **Quick Start**: Installation and development commands
- **Documentation**: Links to comprehensive documentation

**Update Triggers:**
- Major feature additions
- Game design changes
- Technology stack updates
- Per release cycle

### 5. Brief (`brief.md`)

A concise summary of the project for quick context.

**Sections:**
- **Core Pillars**: Key game pillars and focus areas
- **Current Focus**: What the team is currently working on
- **Technology Stack**: Summary of technologies used
- **Next Steps**: Immediate upcoming priorities

**Update Triggers:**
- When focus areas change
- Per sprint or milestone

### 6. System Patterns (`systemPatterns.md`)

Coding conventions and architecture patterns.

**Sections:**
- **Code Style Guidelines**: Python style, naming, documentation
- **Architecture Patterns**: Event-driven, DI, factory patterns
- **Project Structure Patterns**: Source and test organization
- **Git Workflow**: Branch naming, commit messages, PR process
- **Testing Standards**: Coverage requirements, test structure
- **Error Handling**: Exception hierarchy and patterns
- **Logging Standards**: Log levels and format
- **Performance Guidelines**: Latency and memory targets
- **Configuration Management**: Environment variables and config files

**Update Triggers:**
- When coding standards change
- When new patterns are adopted
- When performance targets are updated

---

## Usage Guidelines

### For Developers

1. **Start of Session**: Review `activeContext.md` to understand current state
2. **During Development**: Update `activeContext.md` with progress and blockers
3. **End of Session**: Ensure `activeContext.md` reflects current state
4. **Milestone Completion**: Update `progress.md` with completed tasks
5. **Pattern Adoption**: Document new patterns in `systemPatterns.md`

### For AI Assistants

1. **Read Memory Bank First**: Always read relevant memory bank files at session start
2. **Maintain Consistency**: When updating files, follow established patterns
3. **Document Decisions**: Record architectural decisions in appropriate files
4. **Update Progress**: Mark tasks as complete when finished
5. **Preserve Context**: Ensure context is preserved when switching between files

### For Code Reviewers

1. **Check Consistency**: Verify memory bank is consistent with code changes
2. **Update Patterns**: Suggest updates to `systemPatterns.md` when new patterns emerge
3. **Track Progress**: Ensure `progress.md` is updated after PR merges

---

## Update Procedures

### Updating Active Context

```markdown
## Current Sprint: [Sprint Name]

### What's Being Worked On

- [Feature/Task]: Status (In Progress/Complete/Blocked)
  - Details about the work

### Open Files (VS Code)
- `path/to/file1.py`
- `path/to/file2.py`

### Recent Development Activity
- Summary of recent changes

### Known Issues & Blockers
- **Blocker**: Description and potential solutions
- **Issue**: Description and workaround if available

### Notes for Next Session
1. [ ] Task to continue
2. [ ] Item to investigate
```

### Updating Progress

```markdown
### ✅ Completed Tasks

| Task | Name | Status | Completion Date |
|------|------|--------|-----------------|
| X.X | Task Name | ✅ Complete | YYYY-MM-DD |

### 🚧 In Progress Tasks

| Task | Name | Status | Start Date |
|------|------|--------|------------|
| X.X | Task Name | 🚧 In Progress | YYYY-MM-DD |

### 📋 Upcoming Tasks

| Task | Name | Priority | Dependencies |
|------|------|----------|--------------|
| X.X | Task Name | P1/P2 | Dependencies |
```

### Updating Milestones

```markdown
### Phase X: [Phase Name] ([Complete/In Progress])

- [x] Completed milestone item
- [ ] In-progress milestone item
- [ ] Pending milestone item
```

---

## Best Practices

### 1. Keep It Current

- Update `activeContext.md` at least once per session
- Don't let files become stale (more than 1 week old)
- Mark tasks as complete when they are truly done

### 2. Be Concise

- Use tables for structured data
- Use bullet points for lists
- Avoid redundant information (reference other files when possible)

### 3. Maintain Consistency

- Use the same format for similar items
- Follow established naming conventions
- Keep file structure consistent across updates

### 4. Link Related Information

- Reference other memory bank files when relevant
- Link to external documentation when appropriate
- Use relative paths for internal references

### 5. Document Decisions

- Record the "why" behind architectural decisions
- Note alternatives considered and why they were rejected
- Include context for future maintainers

---

## Integration with Development Workflow

### Git Integration

```bash
# Typical workflow
git checkout -b feature/new-feature
# ... development work ...
git add .kilocode/rules/memory-bank/
git commit -m "docs: update memory bank with new feature context"
```

### Pre-commit Hook

Consider adding a pre-commit hook to validate memory bank consistency:

```yaml
# .pre-commit-config.yaml
- repo: local
  hooks:
    - id: validate-memory-bank
      name: Validate Memory Bank
      entry: python scripts/validate_memory_bank.py
      language: system
      pass_filenames: false
```

### CI/CD Integration

Memory bank updates can be automated with CI/CD:
- Auto-update `progress.md` when PRs are merged
- Generate metrics reports from CI data
- Sync milestone status with project management tools

---

## File Naming Conventions

| File | Naming Pattern |
|------|---------------|
| Active Context | `activeContext.md` |
| Project Context | `context.md` |
| Progress | `progress.md` |
| Project Brief | `projectbrief.md` |
| Brief | `brief.md` |
| System Patterns | `systemPatterns.md` |

**Note**: File names use PascalCase for readability. Always use the exact names as listed above to ensure tools can locate them.

---

## Troubleshooting

### Files Out of Sync

**Problem**: Memory bank files contain conflicting information.

**Solution**: 
1. Identify the source of conflict
2. Update the authoritative source
3. Propagate changes to dependent files
4. Verify consistency across all files

### Stale Information

**Problem**: Information hasn't been updated in over a week.

**Solution**:
1. Review all memory bank files
2. Update `activeContext.md` with current state
3. Check if any tasks should be marked complete
4. Verify upcoming tasks are still relevant

### Missing Information

**Problem**: Key context is not documented anywhere.

**Solution**:
1. Determine the appropriate file for the information
2. Add the information following established patterns
3. Cross-reference with related information
4. Update relevant sections in other files

---

## Examples

### Example: Starting a New Feature

1. **Update `activeContext.md`**:
   ```markdown
   ### What's Being Worked On
   - **New Feature X**: In Progress
     - Implementing core functionality
     - Test file: `tests/test_new_feature.py`

   ### Open Files (VS Code)
   - `src/kaiju_guardians/features/new_feature.py`
   - `tests/test_new_feature.py`

   ### Recent Development Activity
   - Started implementation of New Feature X

   ### Notes for Next Session
   1. [ ] Complete core functionality
   2. [ ] Add unit tests
   3. [ ] Update documentation
   ```

2. **Update `progress.md`**:
   ```markdown
   ### 🚧 In Progress Tasks
   | Task | Name | Status | Start Date |
   |------|------|--------|------------|
   | X.X | New Feature X | 🚧 In Progress | 2025-12-29 |
   ```

3. **Update milestones if needed** in `progress.md`

### Example: Completing a Task

1. **Update `activeContext.md`**:
   ```markdown
   ### Recent Development Activity
   - Completed New Feature X implementation

   ### Known Issues & Blockers
   ### Current Blocker
   None

   ### Notes for Next Session
   1. [ ] Start Feature Y
   ```

2. **Update `progress.md`**:
   ```markdown
   ### ✅ Completed Tasks
   | Task | Name | Status | Completion Date |
   |------|------|--------|-----------------|
   | X.X | New Feature X | ✅ Complete | 2025-12-29 |

   ### 🚧 In Progress Tasks
   | Task | Name | Status | Start Date |
   |------|------|--------|------------|
   | X.X | Feature Y | 🚧 In Progress | 2025-12-29 |
   ```

3. **Update milestone checkboxes** in `progress.md`

---

## Maintenance

### Weekly Tasks

- [ ] Review `activeContext.md` for staleness
- [ ] Verify `progress.md` task statuses are accurate
- [ ] Check for missing documentation in `systemPatterns.md`

### Monthly Tasks

- [ ] Comprehensive review of all memory bank files
- [ ] Update `context.md` if architecture has changed
- [ ] Refresh `projectbrief.md` if game design has evolved
- [ ] Archive completed sprint information if needed

### Quarterly Tasks

- [ ] Major review of all patterns in `systemPatterns.md`
- [ ] Refactor file structure if needed
- [ ] Update templates to reflect process improvements
- [ ] Document lessons learned for future iterations

---

## References

- **Project Brief**: [projectbrief.md](./projectbrief.md)
- **Project Context**: [context.md](./context.md)
- **Progress Tracking**: [progress.md](./progress.md)
- **System Patterns**: [systemPatterns.md](./systemPatterns.md)
- **Active Context**: [activeContext.md](./activeContext.md)
- **Brief**: [brief.md](./brief.md)

---

*Last Updated: 2025-12-29*
*Document Version: 1.0*
