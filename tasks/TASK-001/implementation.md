# Implementation: TASK-001

## What I built

`POST /repositories` validates the name, HTTP(S) URL and optional description, then registers the repository for the caller. The service rejects exact URL matches across all users and demo repositories. It creates the initial analysis before returning HTTP 201.

## Files changed

- `app/server.py`, `app/service.py`: endpoint and registration logic.
- `tests/test_api.py`, `tests/test_service.py`: registration and validation coverage.
- `docs/api.md`: registration contract and example.

## Tests

`python3 -m unittest` — 28 tests passed.

## Known limits

- Registrations and analyses are held in memory and lost on restart.
- The existing analyzer generates simulated results without fetching the URL.

## Attempts

- Attempt 1: Implemented registration, exact URL uniqueness and immediate analysis.
