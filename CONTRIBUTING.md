# Contributing to Timeshare Exchange Negotiation System

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/your-username/timeshare-negotiation.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes thoroughly
6. Commit with clear messages: `git commit -m "Add feature: description"`
7. Push to your fork: `git push origin feature/your-feature-name`
8. Open a Pull Request

## Development Setup

See [docs/SETUP.md](docs/SETUP.md) for complete setup instructions.

Quick start:
```bash
# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Start services
docker-compose up -d

# Run tests
pytest
```

## Code Style

- **Python**: Follow PEP 8, use Black for formatting
- **Type Hints**: Use type hints for all function signatures
- **Docstrings**: Use Google-style docstrings
- **Imports**: Sort with `isort`

Run formatters:
```bash
black src tests
isort src tests
ruff check src tests
```

## Testing

- Write tests for all new features
- Maintain >80% code coverage
- Run tests before submitting PR:
  ```bash
  pytest --cov=src --cov-report=html
  ```

## Pull Request Guidelines

- **Title**: Clear, descriptive title
- **Description**: Explain what and why, not how
- **Tests**: Include tests for new functionality
- **Documentation**: Update docs if needed
- **Commits**: Squash commits if necessary
- **Review**: Address all review comments

## Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Example**:
```
feat(agents): Add AI router for intelligent workflow decisions

Implemented LLM-powered router that analyzes offer quality and
decides whether to refine strategy, finalize offers, or ask user
for clarification.

Closes #123
```

## Code Review Process

1. Automated checks must pass (tests, linting)
2. At least one maintainer approval required
3. All comments must be resolved
4. No merge conflicts

## Areas for Contribution

### High Priority
- [ ] Additional substitution strategies
- [ ] Performance optimizations
- [ ] Enhanced error handling
- [ ] More comprehensive tests

### Medium Priority
- [ ] UI/UX improvements
- [ ] Additional LLM providers
- [ ] Caching optimizations
- [ ] Documentation improvements

### Low Priority
- [ ] Code refactoring
- [ ] Additional examples
- [ ] Tooling improvements

## Architecture Decisions

For significant changes:
1. Open an issue first to discuss
2. Get consensus from maintainers
3. Document decision in `docs/ARCHITECTURE.md`

## Questions?

- Open an issue for bugs or feature requests
- Check [docs/](docs/) for documentation
- Review existing issues and PRs

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
