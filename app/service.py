"""Business logic for the repository registry.

Every function takes the store and the current user's username. The HTTP layer
in server.py only turns requests into calls to these functions, so new
features usually start here.
"""

import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from . import analyzer


class ServiceError(Exception):
    """Base class for errors the API returns to the caller."""

    status = 400


class Invalid(ServiceError):
    status = 400


class Unauthorized(ServiceError):
    status = 401


class Forbidden(ServiceError):
    status = 403


class NotFound(ServiceError):
    status = 404


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def require_user(store, username):
    user = store.users.get(username)
    if user is None:
        raise Unauthorized(f"Unknown user: {username}")
    return user


def _summary(repo):
    return {"id": repo["id"], "name": repo["name"], "url": repo["url"], "owner": repo["owner"]}


def _get_owned(store, username, repository_id):
    require_user(store, username)
    repo = store.repositories.get(repository_id)
    if repo is None:
        raise NotFound(f"Repository {repository_id} not found")
    if repo["owner"] != username:
        raise Forbidden("You don't have access to this repository")
    return repo


def list_repositories(store, username):
    """The repositories the user owns, oldest first."""
    require_user(store, username)
    return [
        _summary(repo)
        for repo in sorted(store.repositories.values(), key=lambda r: r["id"])
        if repo["owner"] == username
    ]


def _validate_repository_url(url):
    message = "URL must be a valid HTTP or HTTPS URL"
    invalid_characters = r'[\s\x00-\x1f\x7f\ud800-\udfff<>"\\^`{|}]|%(?![0-9a-fA-F]{2})'
    if not isinstance(url, str) or re.search(invalid_characters, url):
        raise Invalid(message)

    try:
        parts = urlsplit(url)
        _ = parts.port  # Accessing port also checks its syntax and range.
    except ValueError as error:
        raise Invalid(message) from error

    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise Invalid(message)

    userinfo, _, host_port = parts.netloc.rpartition("@")
    if "@" in userinfo or not re.fullmatch(r"(?:\[[^\[\]]+\]|[^\[\]:]+)(?::[0-9]*)?", host_port):
        raise Invalid(message)


def register_repository(store, username, body):
    """Register a repository and make its first analysis available immediately."""
    require_user(store, username)
    if not isinstance(body, dict):
        raise Invalid("Body must be a JSON object")

    name = body.get("name")
    if not isinstance(name, str) or not name.strip():
        raise Invalid("Name is required and must be a non-blank string")

    url = body.get("url")
    _validate_repository_url(url)

    description = body.get("description", "")
    if not isinstance(description, str):
        raise Invalid("Description must be a string")

    if any(repo["url"] == url for repo in store.repositories.values()):
        raise Invalid("URL is already registered")

    repository_id = store.next_id
    registered_at = now_utc()
    repo = {
        "id": repository_id,
        "name": name,
        "url": url,
        "description": description,
        "owner": username,
        "registered_at": registered_at,
        "last_scanned_at": registered_at,
    }
    analysis = analyzer.analyze(repo, registered_at)
    store.analyses[repository_id] = analysis
    store.repositories[repository_id] = repo
    store.next_id += 1
    return dict(repo)


def get_repository(store, username, repository_id):
    return dict(_get_owned(store, username, repository_id))


def get_analysis(store, username, repository_id):
    _get_owned(store, username, repository_id)
    return dict(store.analyses[repository_id])


def scan_repository(store, username, repository_id):
    """Run the (pretend) analysis again now and return the new result."""
    repo = _get_owned(store, username, repository_id)
    scanned_at = now_utc()
    repo["last_scanned_at"] = scanned_at
    store.analyses[repository_id] = analyzer.analyze(repo, scanned_at)
    return dict(store.analyses[repository_id])
