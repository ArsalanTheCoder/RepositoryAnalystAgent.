"""Small, defensive client for GitHub's public REST API."""

from __future__ import annotations

import base64
import binascii
import re
from typing import Any
from urllib.parse import urlparse

import requests

API_BASE = "https://api.github.com"
API_VERSION = "2026-03-10"
TIMEOUT_SECONDS = 20
MAX_README_CHARS = 18_000


class GitHubAPIError(RuntimeError):
    """Friendly error raised for GitHub API and repository URL problems."""


def parse_github_repo_url(repo_url: str) -> tuple[str, str]:
    """Return (owner, repo) from a public github.com repository URL."""
    value = (repo_url or "").strip()
    if not value:
        raise GitHubAPIError("Enter a GitHub repository URL first.")

    if not re.match(r"^https?://", value, flags=re.IGNORECASE):
        value = f"https://{value}"

    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"github.com", "www.github.com"}:
        raise GitHubAPIError("Please use a repository URL from github.com.")
    if parsed.username or parsed.password or parsed.port:
        raise GitHubAPIError("The repository URL contains unsupported address details.")

    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) != 2:
        raise GitHubAPIError("Use a repository URL like https://github.com/owner/repository.")

    owner, repo = parts
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", owner):
        raise GitHubAPIError("The GitHub owner name does not look valid.")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", repo) or repo in {".", ".."}:
        raise GitHubAPIError("The repository name does not look valid.")
    return owner, repo


def _headers(github_token: str | None = None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": API_VERSION,
        "User-Agent": "RepoPilot-AI-Repository-Analyst",
    }
    token = (github_token or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _get_json(path: str, github_token: str | None = None) -> dict[str, Any]:
    """GET a fixed GitHub API path and return its JSON object."""
    url = f"{API_BASE}{path}"
    try:
        response = requests.get(
            url,
            headers=_headers(github_token),
            timeout=TIMEOUT_SECONDS,
        )
    except requests.Timeout as exc:
        raise GitHubAPIError("GitHub did not respond in time. Please try again.") from exc
    except requests.RequestException as exc:
        raise GitHubAPIError("Could not connect to GitHub. Check the app's internet connection.") from exc

    if response.status_code == 404:
        raise GitHubAPIError("Repository not found, or it is private. RepoPilot supports public repositories.")
    if response.status_code == 403:
        remaining = response.headers.get("X-RateLimit-Remaining")
        if remaining == "0":
            reset = response.headers.get("X-RateLimit-Reset")
            hint = f" The limit may reset at Unix time {reset}." if reset else ""
            raise GitHubAPIError("GitHub's API rate limit has been reached." + hint)
        raise GitHubAPIError("GitHub denied this request. Check access or try again later.")
    if response.status_code == 401:
        raise GitHubAPIError("The optional GitHub token was rejected. Remove it or enter a valid token.")
    if response.status_code == 429:
        raise GitHubAPIError("GitHub is rate-limiting requests. Please wait and try again.")
    if not response.ok:
        raise GitHubAPIError(f"GitHub API returned HTTP {response.status_code}.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise GitHubAPIError("GitHub returned an unexpected response.") from exc
    if not isinstance(payload, dict):
        raise GitHubAPIError("GitHub returned an unexpected response format.")
    return payload


def get_repository_info(owner: str, repo: str, github_token: str | None = None) -> dict[str, Any]:
    """Fetch repository metadata from GET /repos/{owner}/{repo}."""
    data = _get_json(f"/repos/{owner}/{repo}", github_token)
    license_info = data.get("license") or {}
    owner_info = data.get("owner") or {}
    return {
        "full_name": data.get("full_name", f"{owner}/{repo}"),
        "name": data.get("name", repo),
        "description": data.get("description") or "No repository description provided.",
        "owner": owner_info.get("login", owner),
        "html_url": data.get("html_url", f"https://github.com/{owner}/{repo}"),
        "default_branch": data.get("default_branch", "Unknown"),
        "stargazers_count": data.get("stargazers_count", 0),
        "forks_count": data.get("forks_count", 0),
        "open_issues_count": data.get("open_issues_count", 0),
        "watchers_count": data.get("watchers_count", 0),
        "size_kb": data.get("size", 0),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
        "pushed_at": data.get("pushed_at"),
        "license": license_info.get("spdx_id") or license_info.get("name") or "Not specified",
        "visibility": data.get("visibility", "public"),
        "archived": bool(data.get("archived", False)),
        "topics": data.get("topics") or [],
    }


def get_repository_languages(owner: str, repo: str, github_token: str | None = None) -> dict[str, int]:
    """Fetch language byte counts from GET /repos/{owner}/{repo}/languages."""
    data = _get_json(f"/repos/{owner}/{repo}/languages", github_token)
    result: dict[str, int] = {}
    for language, byte_count in data.items():
        try:
            result[str(language)] = int(byte_count)
        except (TypeError, ValueError):
            continue
    return result


def get_repository_readme(owner: str, repo: str, github_token: str | None = None) -> dict[str, Any]:
    """Fetch and decode README content from GET /repos/{owner}/{repo}/readme."""
    data = _get_json(f"/repos/{owner}/{repo}/readme", github_token)
    content = data.get("content") or ""
    encoding = data.get("encoding")

    if encoding == "base64" and content:
        try:
            decoded = base64.b64decode(content.replace("\n", ""), validate=False).decode("utf-8", errors="replace")
        except (binascii.Error, ValueError) as exc:
            raise GitHubAPIError("GitHub's README content could not be decoded.") from exc
    elif content:
        decoded = str(content)
    else:
        download_url = data.get("download_url") or ""
        parsed = urlparse(download_url)
        if parsed.hostname != "raw.githubusercontent.com" or parsed.scheme != "https":
            raise GitHubAPIError("GitHub returned README content in an unsupported format.")
        try:
            raw_response = requests.get(download_url, headers=_headers(github_token), timeout=TIMEOUT_SECONDS)
            raw_response.raise_for_status()
            decoded = raw_response.text
        except requests.RequestException as exc:
            raise GitHubAPIError("Could not download the repository README.") from exc

    return {
        "name": data.get("name", "README"),
        "path": data.get("path", "README.md"),
        "html_url": data.get("html_url"),
        "size": data.get("size", len(decoded.encode("utf-8"))),
        "content": decoded[:MAX_README_CHARS],
        "truncated": len(decoded) > MAX_README_CHARS,
    }


def get_repository_dashboard(owner: str, repo: str, github_token: str | None = None) -> dict[str, Any]:
    """Fetch dashboard data while allowing optional endpoints to fail independently.

    Repository metadata is essential and therefore raises on failure. Language
    statistics and README content are optional: some valid repositories do not
    expose one or both, so their errors are returned for the UI to explain.
    """
    info = get_repository_info(owner, repo, github_token)
    try:
        languages: dict[str, Any] = get_repository_languages(owner, repo, github_token)
        language_error = None
    except GitHubAPIError as exc:
        languages = {}
        language_error = str(exc)

    try:
        readme: dict[str, Any] = get_repository_readme(owner, repo, github_token)
    except GitHubAPIError as exc:
        readme = {"content": "", "error": str(exc), "path": "README"}

    return {
        "info": info,
        "languages": languages,
        "language_error": language_error,
        "readme": readme,
    }
