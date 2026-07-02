"""
GitHub MCP Server for CareerNova
================================
Exposes GitHub profile and repository data via the Model Context Protocol.
Uses the GitHub REST API with optional Personal Access Token authentication.
"""

import os
import json
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("GitHubProfileServer")

GITHUB_API_BASE = "https://api.github.com"


def _get_headers() -> dict:
    """Build request headers with optional GitHub PAT authentication."""
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "CareerNova-MCP-Server",
    }
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN") or os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"
    return headers


@mcp.tool()
async def get_user_profile(username: str) -> str:
    """
    Fetch a GitHub user's public profile information.
    Returns: name, bio, company, location, blog, followers, following,
    public_repos count, created_at, avatar_url, and html_url.
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{GITHUB_API_BASE}/users/{username}",
            headers=_get_headers(),
            timeout=15,
        )
        if resp.status_code == 404:
            return json.dumps({"error": f"GitHub user '{username}' not found."})
        resp.raise_for_status()
        data = resp.json()

    profile = {
        "username": data.get("login"),
        "name": data.get("name"),
        "bio": data.get("bio"),
        "company": data.get("company"),
        "location": data.get("location"),
        "blog": data.get("blog"),
        "email": data.get("email"),
        "followers": data.get("followers"),
        "following": data.get("following"),
        "public_repos": data.get("public_repos"),
        "public_gists": data.get("public_gists"),
        "created_at": data.get("created_at"),
        "avatar_url": data.get("avatar_url"),
        "html_url": data.get("html_url"),
        "hireable": data.get("hireable"),
        "twitter_username": data.get("twitter_username"),
    }
    return json.dumps(profile, indent=2)


@mcp.tool()
async def get_user_repos(username: str, max_repos: int = 30) -> str:
    """
    Fetch a GitHub user's public repositories sorted by most recently updated.
    Returns: repo name, description, primary language, stars, forks, topics,
    last updated date, and HTML URL for each repository.
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{GITHUB_API_BASE}/users/{username}/repos",
            headers=_get_headers(),
            params={
                "sort": "updated",
                "direction": "desc",
                "per_page": min(max_repos, 100),
                "type": "owner",
            },
            timeout=15,
        )
        if resp.status_code == 404:
            return json.dumps({"error": f"GitHub user '{username}' not found."})
        resp.raise_for_status()
        raw_repos = resp.json()

    repos = []
    for r in raw_repos:
        if r.get("fork"):
            continue
        repos.append({
            "name": r.get("name"),
            "description": r.get("description"),
            "language": r.get("language"),
            "stars": r.get("stargazers_count"),
            "forks": r.get("forks_count"),
            "topics": r.get("topics", []),
            "updated_at": r.get("updated_at"),
            "html_url": r.get("html_url"),
            "homepage": r.get("homepage"),
            "is_template": r.get("is_template"),
            "license": r.get("license", {}).get("spdx_id") if r.get("license") else None,
        })

    return json.dumps(repos, indent=2)


@mcp.tool()
async def get_repo_details(owner: str, repo: str) -> str:
    """
    Fetch detailed information about a specific GitHub repository,
    including the README content, languages breakdown, and recent commits.
    """
    headers = _get_headers()
    async with httpx.AsyncClient() as client:
        # Fetch repo info
        repo_resp = await client.get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}",
            headers=headers,
            timeout=15,
        )
        if repo_resp.status_code == 404:
            return json.dumps({"error": f"Repository '{owner}/{repo}' not found."})
        repo_resp.raise_for_status()
        repo_data = repo_resp.json()

        # Fetch languages
        lang_resp = await client.get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/languages",
            headers=headers,
            timeout=15,
        )
        languages = lang_resp.json() if lang_resp.status_code == 200 else {}

        # Fetch README
        readme_text = ""
        readme_resp = await client.get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/readme",
            headers={**headers, "Accept": "application/vnd.github.v3.raw"},
            timeout=15,
        )
        if readme_resp.status_code == 200:
            readme_text = readme_resp.text[:3000]  # Limit for context window

        # Fetch recent commits (last 5)
        commits_resp = await client.get(
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits",
            headers=headers,
            params={"per_page": 5},
            timeout=15,
        )
        recent_commits = []
        if commits_resp.status_code == 200:
            for c in commits_resp.json():
                recent_commits.append({
                    "sha": c.get("sha", "")[:7],
                    "message": c.get("commit", {}).get("message", "").split("\n")[0],
                    "date": c.get("commit", {}).get("author", {}).get("date"),
                    "author": c.get("commit", {}).get("author", {}).get("name"),
                })

    result = {
        "name": repo_data.get("name"),
        "full_name": repo_data.get("full_name"),
        "description": repo_data.get("description"),
        "stars": repo_data.get("stargazers_count"),
        "forks": repo_data.get("forks_count"),
        "open_issues": repo_data.get("open_issues_count"),
        "topics": repo_data.get("topics", []),
        "languages": languages,
        "readme_excerpt": readme_text,
        "recent_commits": recent_commits,
        "created_at": repo_data.get("created_at"),
        "updated_at": repo_data.get("updated_at"),
        "html_url": repo_data.get("html_url"),
    }
    return json.dumps(result, indent=2)


@mcp.tool()
async def get_user_contributions(username: str) -> str:
    """
    Analyze a GitHub user's contribution patterns by examining their
    recent activity events and aggregating language usage across repos.
    """
    headers = _get_headers()
    async with httpx.AsyncClient() as client:
        # Fetch recent events
        events_resp = await client.get(
            f"{GITHUB_API_BASE}/users/{username}/events/public",
            headers=headers,
            params={"per_page": 100},
            timeout=15,
        )
        events = events_resp.json() if events_resp.status_code == 200 else []

        # Fetch repos for language aggregation
        repos_resp = await client.get(
            f"{GITHUB_API_BASE}/users/{username}/repos",
            headers=headers,
            params={"sort": "updated", "per_page": 50, "type": "owner"},
            timeout=15,
        )
        repos = repos_resp.json() if repos_resp.status_code == 200 else []

    # Aggregate event types
    event_counts = {}
    for e in events:
        etype = e.get("type", "Unknown")
        event_counts[etype] = event_counts.get(etype, 0) + 1

    # Aggregate languages across repos
    language_counts = {}
    for r in repos:
        lang = r.get("language")
        if lang:
            language_counts[lang] = language_counts.get(lang, 0) + 1

    # Sort languages by usage
    top_languages = sorted(language_counts.items(), key=lambda x: x[1], reverse=True)

    result = {
        "username": username,
        "total_recent_events": len(events),
        "event_breakdown": event_counts,
        "top_languages": [{"language": l, "repo_count": c} for l, c in top_languages],
        "total_repos_analyzed": len(repos),
        "most_active_repos": [
            {"name": r.get("name"), "updated_at": r.get("updated_at")}
            for r in repos[:5]
        ],
    }
    return json.dumps(result, indent=2)


@mcp.tool()
async def get_user_readme(username: str) -> str:
    """
    Fetch the user's GitHub profile README (from the special username/username repo).
    Returns the raw markdown content if it exists.
    """
    headers = _get_headers()
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{GITHUB_API_BASE}/repos/{username}/{username}/readme",
            headers={**headers, "Accept": "application/vnd.github.v3.raw"},
            timeout=15,
        )
        if resp.status_code == 200:
            return json.dumps({
                "exists": True,
                "content": resp.text[:5000],
            })
        return json.dumps({
            "exists": False,
            "content": None,
            "message": "No profile README found.",
        })


if __name__ == "__main__":
    mcp.run(transport="stdio")
