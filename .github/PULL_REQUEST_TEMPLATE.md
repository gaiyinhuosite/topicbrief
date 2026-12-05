## Summary

<!-- What changed and why. -->

## How to test

```bash
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy src
python -m pytest
```

## Checklist

- [ ] Tests cover the change
- [ ] `summarize.provider: none` still runs without an API key
- [ ] No secrets, credentials, or invented news, quotations, or image URLs
- [ ] Live fetches stay behind a source or summarizer interface
- [ ] CHANGELOG.md is updated for a user-visible change
