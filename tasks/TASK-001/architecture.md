# Architecture: TASK-001

## Approach

- Add `POST /repositories` as a thin HTTP handler that delegates registration to `app/service.py`.
- Validate the required name and URL, allowing only valid HTTP or HTTPS URLs; accept an optional description.
- In the registration service, reject an exact URL match across the entire registry, then create the repository with the caller as owner and a new ID.
- Generate the initial analysis during registration with the existing analyzer so it is immediately available from `GET /repositories/{id}/analysis`.

## Parts that change

- `app/server.py`: expose the registration endpoint and return HTTP 201.
- `app/service.py`: validate input, enforce global exact-URL uniqueness, create the repository and initial analysis.
- `app/store.py`: use its existing repository, analysis, and next-ID state; no persistence changes.
- `tests/test_api.py`, `tests/test_service.py`, and `docs/api.md`: cover and document the new behavior.

## Interface

- `POST /repositories`; JSON body: `name` and `url` required, `description` optional.
- Success: HTTP 201 with the created repository details, including its generated ID and caller as owner. Its analysis is retrievable immediately through the existing analysis endpoint.
- Errors: HTTP 400 for missing/invalid fields, invalid URL schemes or an exact URL duplicate; HTTP 401 for an unknown caller.

## Risks and limits

- The registry is in memory, so registrations and analyses are lost when the service restarts.
- URL uniqueness is intentionally exact-string matching; do not normalize URLs, since distinct URL strings are eligible under the requirements.

## Security notes

<!-- Filled in by SECURITY when a risk is reported: what was found, where, and what must change. -->
