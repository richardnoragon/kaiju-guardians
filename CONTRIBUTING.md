# Contributing to Kaiju Guardians: Earth's Protectors

Thank you for your interest in contributing to **Kaiju Guardians: Earth's Protectors**! This guide will help you get started with contributing to our project.

## 🤝 How to Contribute

### Reporting Issues

Before creating an issue, please check existing issues to avoid duplicates.

**Bug Reports should include:**
- Clear, descriptive title
- Steps to reproduce the bug
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Screenshots or error logs if applicable

**Feature Requests should include:**
- Clear description of the proposed feature
- Use case and motivation
- Possible implementation approach
- Consideration of alternatives

### Development Setup

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/yourusername/RsKGEP.git
   cd RsKGEP
   ```
3. **Create a virtual environment**:
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS/Linux
   source venv/bin/activate
   ```
4. **Install dependencies**:
   ```bash
   pip install -r requirements-dev.txt
   ```
5. **Install pre-commit hooks**:
   ```bash
   pre-commit install
   ```

### Making Changes

1. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. **Make your changes** following our coding standards
3. **Write tests** for new functionality
4. **Run tests** to ensure everything works:
   ```bash
   pytest
   ```
5. **Run code quality checks**:
   ```bash
   black src/ tests/
   pylint src/
   mypy src/
   ```

### Submitting Changes

1. **Commit your changes** with descriptive messages:
   ```bash
   git commit -m "feat: add new combat ability system"
   ```
2. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```
3. **Create a Pull Request** on GitHub

## 📋 Coding Standards

### Python Style Guide

- Follow **PEP 8** style guide
- Use **Black** for code formatting
- Use **type hints** for all function parameters and return values
- Write **comprehensive docstrings** for all public functions and classes

### Commit Message Convention

We use conventional commit messages:

```
type(scope): description

[optional body]

[optional footer]
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples:**
- `feat(combat): add elemental damage system`
- `fix(ui): resolve button alignment issue`
- `docs(readme): update installation instructions`

### Testing Guidelines

- Write unit tests for all new functions and classes
- Maintain test coverage above 90%
- Include integration tests for major features
- Test edge cases and error conditions

### Documentation

- Update README.md for new features or setup changes
- Add docstrings to all public APIs
- Include examples in docstrings when helpful
- Update design documents for significant changes

## 🏷️ Issue and PR Labels

**Priority:**
- `priority-high`: Critical issues or important features
- `priority-medium`: Standard priority
- `priority-low`: Nice to have improvements

**Type:**
- `bug`: Something isn't working
- `enhancement`: New feature or improvement
- `documentation`: Documentation improvements
- `question`: Further information is requested

**Status:**
- `good-first-issue`: Good for newcomers
- `help-wanted`: Extra attention needed
- `in-progress`: Currently being worked on
- `ready-for-review`: Ready for code review

## 🎮 Game Development Guidelines

### Asset Creation

- **Images**: Use PNG format with transparency where needed
- **Audio**: Prefer OGG format for compatibility
- **Sprites**: Follow consistent pixel art style
- **Animations**: 60 FPS for smooth gameplay

### Performance Considerations

- Target 60 FPS on modest hardware
- Optimize asset loading and memory usage
- Profile performance-critical code
- Use efficient algorithms for collision detection

### Accessibility

- Support keyboard and gamepad input
- Include colorblind-friendly palettes
- Provide adjustable difficulty settings
- Consider screen reader compatibility

## 🧪 Testing Strategy

### Manual Testing

- Test on different screen resolutions
- Verify gameplay balance and difficulty
- Check for visual and audio glitches
- Validate save/load functionality

### Automated Testing

- Unit tests for game logic
- Integration tests for systems
- Performance benchmarks
- Regression tests for bug fixes

## 📞 Getting Help

- **GitHub Discussions**: For questions and community chat
- **Issues**: For bug reports and feature requests
- **Email**: [contact email if available]
- **Discord**: [server link if available]

## 🏆 Recognition

Contributors will be recognized in:
- README.md contributors section
- In-game credits
- Release notes for significant contributions
- Project documentation

## 📄 Code of Conduct

We are committed to providing a welcoming and inclusive experience for everyone. Please:

- Be respectful and considerate
- Use inclusive language
- Accept constructive criticism gracefully
- Focus on what's best for the community
- Show empathy towards other community members

## 🎯 Development Roadmap

Current development priorities:

1. **Core Engine**: Basic game loop and rendering
2. **Character System**: Player abilities and progression
3. **Zone Implementation**: Starting with Temple of Titans
4. **Puzzle Mechanics**: Core puzzle framework
5. **Multiplayer**: Co-op gameplay implementation
6. **Polish**: UI/UX improvements and optimization

Thank you for contributing to Kaiju Guardians: Earth's Protectors! Together, we're building something amazing! 🦖🦍🔥
