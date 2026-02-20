# Contributing to RAG Q&A System

Thank you for your interest in contributing. This document outlines the process and guidelines.

## Development Setup

1. Fork the repository
2. Clone your fork:
```bash
git clone https://github.com/yourusername/rag-system.git
cd rag-system
```

3. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

4. Install development dependencies:
```bash
pip install pytest pytest-asyncio black isort mypy
```

## Making Changes

1. Create a feature branch:
```bash
git checkout -b feature/your-feature-name
```

2. Make your changes
3. Format code:
```bash
black app/ tests/
isort app/ tests/
```

4. Run tests:
```bash
pytest tests/ -v
```

5. Commit with clear message:
```bash
git commit -m "Add feature: description"
```

## Commit Message Guidelines

Format: `<type>: <description>`

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `refactor`: Code refactoring
- `test`: Test additions/changes
- `chore`: Maintenance tasks

Example:
```
feat: add batch document upload endpoint
fix: resolve rate limit counter reset bug
docs: update API usage examples
```

## Pull Request Process

1. Update documentation if needed
2. Add tests for new functionality
3. Ensure all tests pass
4. Push to your fork
5. Open pull request with description of changes

## Code Style

- Follow PEP 8
- Use type hints
- Write docstrings for public functions
- Keep functions focused and small
- Add comments for complex logic

## Testing

- Write tests for new features
- Maintain >80% code coverage
- Test both success and error paths
- Use descriptive test names

## Questions

Open an issue for:
- Bug reports
- Feature requests
- Questions about usage

Include:
- Clear description
- Steps to reproduce (for bugs)
- Expected vs actual behavior
- Environment details (OS, Python version)

## Code of Conduct

- Be respectful and constructive
- Focus on the code, not the person
- Accept feedback gracefully
- Help others learn

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
