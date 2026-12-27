# Contributing

## Development

The integration is in `custom_components/assist_search_router`. The config flow
is in `config_flow.py`, routing and the request counter are in
`conversation.py`, and search and page retrieval are in `search.py` and
`web_evidence.py`.

Use Python 3.14.2 or newer for the Home Assistant test dependency in
`requirements_test.txt`. In a virtual environment, install the test
dependencies and run the tests from the repository root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements_test.txt
python -m pytest
```

The tests use Home Assistant fixtures and mock cloud calls. Do not add API
keys, recordings or real household data to test fixtures. When changing
routing, cover local success, failed actions, fallback eligibility and the
monthly limit. When changing search, cover timeouts and URL validation.

## Documentation

Update the setup and privacy guides when changing options, external requests
or usage limits. Use example entity IDs and hostnames in documentation and
tests.
