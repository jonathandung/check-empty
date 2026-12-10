# Support Guidelines

Thank you for using check-empty! This document outlines how to get help.

Before jumping to seek support as follows, do skim through
[the readme](https://github.com/jonathandung/check-empty).

## Bug Reports

If you've found a bug, please
[check if it's already reported](https://github.com/jonathandung/check-empty/issues).
If so, participate meaningfully there. Otherwise, create a new issue.

## Feature Requests

Have an idea? We'd love to hear it!

- Search existing issues to avoid duplicates
- Explain the use case and expected behaviour
- Include examples

## Questions

### Community Support

- [GitHub Discussions](https://github.com/jonathandung/check-empty/discussions)
- Stack Overflow: Tag questions with `[python]` and `[check-empty]`

### Quick Questions

For quick questions, consider:

- Checking existing issues/discussions
- Reading the FAQ section below
- Asking in community channels

## Common Issues & Solutions

### Installation Problems

Update your package installer, then try the following fixes:

If installed as a tool:

```bash
uv tool install -U check-empty # Upgrade
uv tool uninstall check-empty && uv tool install check-empty # Clean install
```

If installed as a package:

```bash
# uv
uv pip install -U check-empty # Upgrade
uv pip uninstall check-empty && uv pip install check-empty # Clean install

# pip
pip install -U check-empty # Upgrade
pip uninstall check-empty && pip install check-empty # Clean install

# pipx, installed with pip
pip install -U pipx
pipx ensurepath
```

### Import Errors

Check if check-empty is installed:

```bash
pip show check-empty # pip
uv pip show check-empty # uv
```

If the package is not working, check `sys.path` in your Python installation.

## Response Times

- Bug reports: 3 days
- Feature requests: Reviewed biweekly
- Security issues: 1 day
- General questions: Community-driven

## Remarks

Don't:

- Bump issues with +1 or "me too"
- Email maintainers unless urgent
- Ask about ETA of features/fixes
- Post API keys or passwords

Instead:

- React to issues
- Open discussions or issues, or a pull request if the problem is easily fixable
- Be patient

Once again, thank you for supporting this project. Happy programming!
