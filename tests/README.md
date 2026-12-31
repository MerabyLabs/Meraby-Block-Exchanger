# Regression tests

All unit and integration tests live in this directory. Reusable blueprint inputs are in fixtures/. Run the complete suite from the repository root with python -m pytest -q. The portable runtime does not include the test tree. CI exercises the same test discovery on Windows and Linux with Python 3.11 and 3.12.
