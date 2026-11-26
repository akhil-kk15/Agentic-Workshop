# Requirements: TASK-001

## The request in one sentence

Let users register a repository they own by providing its name and URL, with an optional short description and an analysis available immediately.

## Acceptance criteria

- **AC1.** A known caller can submit a repository name and URL to `POST /repositories` and receive HTTP 201 with the new repository. Its owner is the caller, and it appears in the caller’s repository list.
- **AC2.** Registration succeeds without a description. If a short description is provided, it appears in the repository details.
- **AC3.** The owner can retrieve the new repository’s analysis immediately after registration without requesting a scan.
- **AC4.** A request missing the name or URL returns HTTP 400 and creates no repository.
- **AC5.** Registration accepts any valid HTTP or HTTPS URL, including one on a self-hosted domain. Invalid URLs and URLs with other schemes are rejected without creating a repository.
- **AC6.** A request whose URL exactly matches any registered URL is rejected without creating a second repository. This applies across users and includes the demo repositories. A different URL string is eligible even if it points to the same repository.

## Assumptions

- The existing registry rules for identifying callers and restricting repository access to owners apply.

## Open questions

- None.

## Decisions

- **Business follow-up.** Registering the same URL twice should not be possible.
- **Product Owner.** Accept any valid HTTP or HTTPS URL, including self-hosted repositories.
- **Product Owner.** Compare exact URL values across all users, including the demo repositories.

## Out of scope

- Editing or deleting a repository.

## Product Owner decision

**ACCEPTED.** Users can register their own repository with an optional description, retrieve its analysis immediately, and cannot register an exact duplicate URL.
