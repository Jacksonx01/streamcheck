# Contributing

Thanks for helping make streaming feel measurable.

```bash
git clone https://github.com/Jacksonx01/streamcheck.git
cd streamcheck
pip install -e .
python -m unittest discover -s tests -v
streamcheck --demo
```

- Standard library only; please keep it that way. Python 3.9+ must work.
- Statistics changes need unit tests on synthetic timestamps.
- Never add a feature that prints header values or accepts secrets in argv.
- One change per PR; update `CHANGELOG.md` under "Unreleased" and both
  READMEs when behavior changes.
