"""
GitHub OSS Agent
================
Finds relevant open source projects on GitHub that the user can contribute to,
based on their profile and the target job they're interested in.
Uses GitHub Search API + Gemini for personalized recommendations.
"""

import os
import json
import httpx
from google import genai
from google.genai import types as genai_types


async def _search_github_repos(query: str, language: str = None) -> list:
    """Search GitHub for repositories matching a query."""
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"token {token}"

    search_q = f"{query} stars:>50 is:public"
    if language:
        search_q += f" language:{language}"

    params = {
        "q": search_q,
        "sort": "stars",
        "order": "desc",
        "per_page": 10,
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.github.com/search/repositories",
                params=params,
                headers=headers,
                timeout=15.0,
            )
            if response.status_code == 200:
                data = response.json()
                repos = []
                for item in data.get("items", [])[:10]:
                    repos.append({
                        "name": item.get("full_name", ""),
                        "description": item.get("description", "") or "",
                        "url": item.get("html_url", ""),
                        "stars": item.get("stargazers_count", 0),
                        "language": item.get("language", ""),
                        "topics": item.get("topics", []),
                        "open_issues": item.get("open_issues_count", 0),
                        "updated_at": item.get("updated_at", ""),
                    })
                return repos
            else:
                return []
    except Exception:
        return []


async def github_oss_agent_node(state: dict) -> dict:
    """
    Finds relevant open source projects based on the user's profile and target job.
    Uses GitHub Search API to find repos, then Gemini to rank and explain relevance.
    """
    logs = list(state.get("agent_logs", []))
    logs.append({"agent": "GitHubOSSAgent", "action": "Searching for relevant open source projects..."})

    combined_profile = state.get("combined_profile", {}) or {}
    target_job = state.get("target_job", {}) or {}

    # Build search terms from the target job and user skills
    job_title = target_job.get("title", "")
    job_company = target_job.get("company_type") or target_job.get("company", "")
    user_skills = combined_profile.get("primary_skills", []) or []
    career_focus = combined_profile.get("career_focus", "")

    # Determine primary language
    tech_stack = combined_profile.get("tech_stack", {})
    primary_language = None
    if isinstance(tech_stack, dict):
        langs = tech_stack.get("languages", [])
        if langs and isinstance(langs, list):
            primary_language = langs[0]
    if not primary_language and user_skills:
        primary_language = user_skills[0]

    # Build search queries
    search_terms = []
    if job_title:
        # Extract key tech words from job title
        search_terms.append(job_title.lower().replace("engineer", "").replace("developer", "").strip())
    if career_focus:
        search_terms.append(career_focus)
    if user_skills:
        search_terms.extend(user_skills[:3])

    # Deduplicate and search
    seen = set()
    all_repos = []
    for term in search_terms[:4]:
        term_clean = term.strip().lower()
        if term_clean and term_clean not in seen and len(term_clean) > 2:
            seen.add(term_clean)
            repos = await _search_github_repos(term_clean, primary_language)
            all_repos.extend(repos)

    if not all_repos:
        # Broader fallback search
        fallback_query = job_title or career_focus or "open source"
        all_repos = await _search_github_repos(fallback_query)

    # Deduplicate repos by name
    unique_repos = {}
    for r in all_repos:
        if r["name"] not in unique_repos:
            unique_repos[r["name"]] = r
    all_repos = list(unique_repos.values())[:15]

    if not all_repos:
        logs.append({"agent": "GitHubOSSAgent", "action": "⚠️ No repositories found."})
        return {
            "oss_recommendations": [],
            "agent_logs": logs,
            "completed_agents": list(state.get("completed_agents", [])) + ["github_oss"],
        }

    logs.append({"agent": "GitHubOSSAgent", "action": f"Found {len(all_repos)} repos, analyzing relevance with AI..."})

    # Use Gemini to pick the best repos and explain why
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    client = genai.Client(api_key=api_key)

    skills_text = ", ".join(user_skills[:8]) if user_skills else "general programming"

    prompt = f"""You are a career advisor helping a developer find open source projects to contribute to.

The candidate wants to become a "{job_title}" at companies like "{job_company}".
Their skills: {skills_text}

Here are GitHub repositories found:
{json.dumps(all_repos, indent=2, default=str)}

Select the TOP 5 most relevant repositories for this candidate and for each provide:
- name: The repository full name (owner/repo)
- description: A short description of what the project does
- url: The GitHub URL
- why_contribute: 2-3 sentences explaining why contributing to this project would help the candidate land the target job
- getting_started_advice: 1-2 sentences on how to start contributing (e.g. look at good-first-issue labels, read CONTRIBUTING.md, etc.)
- relevance_score: 1-100 how relevant this project is to the target role

Return ONLY a JSON object with key "projects" containing an array of the 5 project objects.
No markdown formatting or code fences."""

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "projects": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "name": {"type": "STRING"},
                                    "description": {"type": "STRING"},
                                    "url": {"type": "STRING"},
                                    "why_contribute": {"type": "STRING"},
                                    "getting_started_advice": {"type": "STRING"},
                                    "relevance_score": {"type": "INTEGER"},
                                }
                            }
                        }
                    }
                }
            )
        )

        result = json.loads(response.text)
        projects = result.get("projects", [])

        logs.append({"agent": "GitHubOSSAgent", "action": f"✅ Recommended {len(projects)} open source projects."})

        return {
            "oss_recommendations": projects,
            "agent_logs": logs,
            "completed_agents": list(state.get("completed_agents", [])) + ["github_oss"],
        }
    except Exception as e:
        logs.append({"agent": "GitHubOSSAgent", "action": f"AI analysis error: {str(e)}"})
        # Return raw repos as fallback
        fallback = []
        for r in all_repos[:5]:
            fallback.append({
                "name": r["name"],
                "description": r["description"],
                "url": r["url"],
                "why_contribute": f"This project uses technologies relevant to {job_title or 'your target role'}. Contributing here demonstrates practical experience.",
                "getting_started_advice": "Check the Issues tab for 'good first issue' or 'help wanted' labels to find beginner-friendly tasks.",
                "relevance_score": 70,
            })
        return {
            "oss_recommendations": fallback,
            "agent_logs": logs,
            "completed_agents": list(state.get("completed_agents", [])) + ["github_oss"],
        }
