# QA: TASK-001

<!-- Owner: QA. Check against requirements.md, not against implementation.md. -->

## Attempt

Attempt 1

## Checks from the acceptance criteria

| Criterion | My test (in `tests/test_qa_task001.py`) | Result | Evidence |
|---|---|---|---|
| AC1 | `QaTask001Tests.test_ac1_known_caller_registers_repository_and_lists_it` | PASS | `python3 -m unittest -v` → `test_ac1_known_caller_registers_repository_and_lists_it ... ok` (HTTP 201 returned, `owner: "chen"`, appears in Chen's `GET /repositories` and not Alice's) |
| AC2 | `QaTask001Tests.test_ac2_optional_description_omitted_and_provided` | PASS | `python3 -m unittest -v` → `test_ac2_optional_description_omitted_and_provided ... ok` (HTTP 201 without description defaults to `""`; provided description is returned in `POST /repositories` and `GET /repositories/{id}`) |
| AC3 | `QaTask001Tests.test_ac3_analysis_available_immediately_without_scan` | PASS | `python3 -m unittest -v` → `test_ac3_analysis_available_immediately_without_scan ... ok` (`GET /repositories/{id}/analysis` immediately returns HTTP 200 with full analysis payload matching the new repository ID) |
| AC4 | `QaTask001Tests.test_ac4_missing_name_or_url_returns_400_and_creates_nothing` | PASS | `python3 -m unittest -v` → `test_ac4_missing_name_or_url_returns_400_and_creates_nothing ... ok` (missing/blank/whitespace `name` or missing/empty `url` returns HTTP 400 and store repository count remains unchanged) |
| AC5 | `QaTask001Tests.test_ac5_url_scheme_and_format_validation_including_self_hosted` | PASS | `python3 -m unittest -v` → `test_ac5_url_scheme_and_format_validation_including_self_hosted ... ok` (`http://` and `https://` self-hosted URLs return HTTP 201; `ssh://`, `git://`, `ftp://`, malformed URLs return HTTP 400 without creating repositories) |
| AC6 | `QaTask001Tests.test_ac6_exact_duplicate_url_rejected_across_users_and_distinct_string_allowed` | PASS | `python3 -m unittest -v` → `test_ac6_exact_duplicate_url_rejected_across_users_and_distinct_string_allowed ... ok` (duplicate of seed repo URL or another user's registered URL returns HTTP 400; distinct URL string `.git` suffix succeeds with HTTP 201) |

## Other checks

- **Wrong inputs (`QaTask001Tests.test_other_wrong_input_non_object_body_and_unknown_user`):** Non-object JSON body (`["not", "an", "object"]`) and non-string description (`123`) return HTTP 400; unknown caller (`X-User: intruder`) returns HTTP 401; no repository is created (`python3 -m unittest -v` → `ok`).
- **Pre-existing functionality (`QaTask001Tests.test_existing_behavior_before_change`):** `GET /health` returns 200 `{"status": "ok"}`, `GET /repositories/1` returns seed repository `payments-api` for `alice` and 403 for `bob`, and `POST /repositories/1/scan` returns 200 (`python3 -m unittest -v` → `ok`, full suite `Ran 36 tests in 1.077s / OK`).

## Verdict

PASSED

## Failure type

None.
