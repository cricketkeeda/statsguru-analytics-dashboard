# Contributing

Thanks for your interest! This is a small, non-commercial learning project, and contributions are
welcome.

## Good first contributions

- **Verify Statsguru parameter codes.** Build a query with Statsguru's own advanced-filter form,
  compare the URL with what this app generates, and fix any mismatched codes in `config.py`.
  Mention the Statsguru URL you checked against in your PR.
- **Parsing fixes** for views that don't clean up nicely (bowling, partnerships, grouped views).
- **New reference charts**, especially for bowling, partnerships and team views.

## Ground rules

- **Never commit data fetched from ESPNcricinfo.** Use small hand-written HTML fixtures in
  `tests/fixtures/` with made-up or illustrative values.
- Don't add features that hide automation, evade bot detection or increase request volume
  (more pages, shorter delays, parallel requests, proxy rotation). PRs like these will be declined.
- Keep the project non-commercial.

## Development setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
ruff check .
streamlit run app.py
```

Keep functions in `scraper.py`, `metrics.py` and `build_statsguru_url()` free of Streamlit calls so
they stay testable. Add a test for every bug fix.
