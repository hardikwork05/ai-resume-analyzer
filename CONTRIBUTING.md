# Contributing

First off, thank you for considering contributing to the AI Resume Analyzer! It's people like you that make open-source a great community.

## How to Contribute

1. **Fork the repository** and clone it locally.
2. **Create a branch** for your feature or bug fix:
   ```bash
   git checkout -b feature/my-awesome-feature
   ```
3. **Set up the development environment**:
   Make sure you have Python 3.11+ installed. Create a virtual environment and install the requirements:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Make your changes**. Ensure that your code follows the existing style conventions. We use `flake8` for linting.
5. **Run the tests**:
   Ensure all existing and new tests pass:
   ```bash
   pytest
   ```
6. **Commit your changes** using descriptive commit messages.
7. **Push to the branch** and submit a Pull Request (PR) against the `main` branch.

## Code Style

- We follow PEP 8 loosely.
- Use type hints wherever possible, especially for FastAPI endpoint signatures and Pydantic models.
- Maximum line length is generally 120 characters.

If you have any questions, feel free to open an issue!
