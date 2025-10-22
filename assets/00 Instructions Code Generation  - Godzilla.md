<!-- filepath: g:\Meine Ablage\Obsidian\Bookinator\Code Generation Instructions - Harmonized.md -->
# Project Code Guidelines and Instructions

## Purpose of This Document

This document provides guidelines and standards for code generation and development 
to maintain consistent, high-quality code across the project.

## General

I, Richard, am programing this project a ai pair programer, we have more knowledge and experience than most teams.

## Project Overview

see PROJECT_OVERVIEW.md

## Technology Stack

- **Programming Languages**: primary pygame
- **Frameworks/Libraries**: [List major frameworks/libraries, e.g., React, Django, etc.]
- **Build Tools**: [List build tools, e.g., Webpack, Maven, etc.]
- **Database**: [Specify database technology, e.g., PostgreSQL, MongoDB, etc.]
- **Other Technologies**: [Any other relevant technologies]

## Project Structure (Suggestion)

kaiju_guardians/
├── core/
│   ├── game_loop.py
│   ├── event_dispatcher.py
│   └── state_manager.py
├── characters/
│   ├── godzilla.py
│   ├── kong.py
│   ├── suko.py
│   └── controller.py
├── puzzles/
│   ├── gravity_collapse.py
│   ├── temporal_distortion.py
│   └── puzzle_manager.py
├── combat/
│   ├── enemy.py
│   ├── combat_system.py
│   └── abilities.py
├── multiplayer/
│   ├── network_manager.py
│   └── sync_handler.py
├── zones/
│   ├── zone_manager.py
│   └── crystal_caverns.py
├── ui/
│   ├── hud.py
│   └── menu.py
├── audio/
│   ├── sound_manager.py
│   └── music.py
├── progression/
│   ├── upgrade_system.py
│   └── achievement_tracker.py
├── narrative/
│   ├── cutscene_manager.py
│   └── dialogue_system.py
├── assets/
│   ├── sprites/
│   ├── audio/
│   └── ui/
├── tests/
│   ├── test_event_dispatcher.py
│   └── test_puzzle_manager.py
├── main.py
├── README.md
├── requirements.txt
└── .gitignore



## Coding Standards

### General Guidelines

- Follow the style guidelines for the respective languages
- If there is no style guide for a language in project, you will state this in the output
- Use meaningful and descriptive names for variables, functions, and classes
- Keep functions small and focused on a single responsibility
- Document complex logic with appropriate comments
- Write code that is readable and maintainable
- Ensure code compatibility with existing project versions
- Prioritize version/release choices that maintain compatibility over newer options
  with potential compatibility risks

### Language-Specific Guidelines

#### [Language 1]

use style guide

#### [Language 2]

use style guide

### Error Handling

1. Guidelines for handling errors and exceptions:
   - Define how errors should be classified (e.g., critical, recoverable)
   - Set up consistent methods for detecting, catching, and resolving exceptions
   - Provide clear instructions for developers on how to gracefully handle failures
   - Ensure that errors don't crash the system and maintain application stability

2. Logging requirements:
   - Define what information should be logged (e.g., timestamps, error type, affected modules)
   - Specify log levels (e.g., info, warning, error, critical)
   - Determine where logs should be stored (e.g., local files, centralized servers)
   - Ensure compliance with privacy and security standards by omitting sensitive data in logs

## Testing Requirements

1. Unit testing expectations:
   - Write tests for each function or module to validate expected outputs for various inputs
   - Ensure that edge cases and error scenarios are adequately tested
   - Utilize automated testing tools to run unit tests consistently
   - Maintain clear documentation for each unit test for future reference

2. Integration testing requirements:
   - Create tests that validate data flow and interaction between connected components
   - Test interfaces between software modules, external systems, or APIs
   - Identify and fix issues like mismatched data types or incorrect dependency handling
   - Perform integration tests after major updates or changes to the system architecture

3. Test coverage goals:
   - Define acceptable test coverage thresholds (e.g., 80% code coverage for critical modules)
   - Prioritize coverage for high-risk or business-critical areas of the application
   - Continuously monitor and report test coverage metrics using appropriate tools
   - Strive for a balance between high test coverage and practical resource constraints

## Documentation Standards

1. Document all public APIs, classes, and methods:
   - Ensure that every public API, class, and method has comprehensive documentation
   - Include details such as purpose, input parameters, output values, return types,
     and any exceptions thrown
   - Use a consistent format or style guide to maintain uniformity across documentation

2. Include usage examples for complex functionality:
   - Provide clear examples demonstrating how to use APIs or methods
   - Include both minimal and advanced use cases
   - Use concise, well-commented code snippets or diagrams where necessary

3. Keep documentation up-to-date when changing code:
   - Make updating documentation a mandatory step in the development process
   - Automate checks to flag outdated documentation tied to changed code sections
   - Conduct periodic audits to ensure documentation reflects the current state of the codebase

## Version Control Practices

- [Branch naming convention]
- [Commit message format]
- [Pull request process]

## Code Review Process

### Code Review Checklist

- [ ] Does the code follow project standards and guidelines?
- [ ] Is the code well-tested?
- [ ] Is the documentation sufficient and up-to-date?
- [ ] Are there any potential security issues?
- [ ] Is the code optimized for performance?
- [ ] Are error cases properly handled?

### Code Review Best Practices

**Do**
- Assume competence & goodwill
- Discuss in person when there's disagreement
- Explain why changes are needed, not just what is wrong
- Ask for the why if something is unclear
- Find an end to reviews rather than dragging them out
- Reply within a reasonable timeframe
- Mention the positives, not just issues

**Don't**
- Don't shame people
- Don't use extreme or very negative language
- Don't discourage tool use
- Don't bikeshed (focus on trivial matters while missing important issues)

## Security Guidelines

- [Input validation requirements]
- [Authentication/authorization best practices]
- [Data protection requirements]
- [Known security risks to avoid]

## Performance Considerations

- [Performance targets]
- [Resource usage guidelines]
- [Optimization priorities]

## Accessibility Requirements

- [Accessibility standards to follow]
- [Testing tools for accessibility]

## Deployment Process

- [Staging environment details]
- [Deployment procedures]
- [Post-deployment verification steps]

## Monitoring and Logging

- [What to log and at what levels]
- [Monitoring tools and setup]

## Dependencies Management

1. How to Add New Dependencies:
   - Specify the process for introducing new dependencies into the project
   - Verify library licenses and document changes in the codebase
   - Ensure compliance with project guidelines or team protocols

2. Versioning Policy:
   - Define how dependency versions are managed (e.g., semantic versioning)
   - Establish procedures for handling deprecated or updated versions

3. Security Scanning Requirements:
   - Outline how dependencies are regularly scanned for vulnerabilities
   - Include policies for responding to security alerts
   - Establish practices for maintaining project integrity with minimal disruption

## Contact Information

- **Project Lead**: [Name] ([contact info])
- **Technical Lead**: [Name] ([contact info])
- **QA Lead**: [Name] ([contact info])
- **Test Automation Lead**: [Name] ([contact info])
- **Additional Resources**: [Links to internal documentation, wikis, etc.]

---

*This template should be customized for each specific project. Remove sections that don't apply and add additional sections as needed.*
