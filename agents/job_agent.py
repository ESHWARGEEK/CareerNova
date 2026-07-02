"""
Job Matcher Agent
=================
Finds tailored job listings based on the target roles identified
by the Career Advisor. Uses JSearch (RapidAPI) as primary source
and Gemini + Google Search grounding as fallback.
"""

import os
import json
import httpx
from google import genai
from google.genai import types as genai_types
from agents.state import AgentState


def _extract_target_role(state: dict) -> str:
    """Extract the best target role from available state data."""
    # 1. Try career_analysis.career_paths
    career_analysis = state.get("career_analysis", {}) or {}
    career_paths = career_analysis.get("career_paths", [])
    if career_paths and isinstance(career_paths, list):
        role = career_paths[0].get("role")
        if role:
            return role

    # 2. Try combined_profile.career_focus
    combined = state.get("combined_profile", {}) or {}
    if combined.get("career_focus"):
        return combined["career_focus"]

    # 3. Try combined_profile.primary_skills
    skills = combined.get("primary_skills", [])
    if skills and isinstance(skills, list):
        return f"{skills[0]} Developer"

    # 4. Try combined_profile.headline
    if combined.get("headline"):
        return combined["headline"]

    return "Software Engineer"


async def _search_jsearch(target_role: str, rapid_api_key: str, logs: list) -> list:
    """Search for jobs using JSearch RapidAPI."""
    jobs = []
    try:
        logs.append({"agent": "JobMatcher", "action": f"Querying JSearch API for '{target_role}'..."})
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://jsearch.p.rapidapi.com/search",
                params={"query": target_role, "num_pages": 1},
                headers={
                    "X-RapidAPI-Key": rapid_api_key,
                    "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
                },
                timeout=15.0
            )
            data = response.json()
            if data and "data" in data and isinstance(data["data"], list):
                for item in data["data"][:5]:
                    location_parts = [
                        item.get("job_city", ""),
                        item.get("job_state", ""),
                        item.get("job_country", "")
                    ]
                    location = ", ".join([p for p in location_parts if p])
                    jobs.append({
                        "title": item.get("job_title", "Unknown Title"),
                        "company_type": item.get("employer_name", "Unknown Company"),
                        "location": location or "Remote",
                        "match_percentage": 85,
                        "reason_for_fit": item.get("job_description", "")[:200] + "...",
                        "search_keywords": item.get("job_apply_link", "") or item.get("job_google_link", ""),
                    })
        if jobs:
            logs.append({"agent": "JobMatcher", "action": f"✅ Found {len(jobs)} jobs via JSearch API."})
        else:
            logs.append({"agent": "JobMatcher", "action": "JSearch returned no results."})
    except Exception as e:
        logs.append({"agent": "JobMatcher", "action": f"JSearch API error: {str(e)}"})
    return jobs


async def _search_gemini_fallback(target_role: str, combined_profile: dict, logs: list) -> list:
    """Fallback: Use Gemini with Google Search grounding to find real job listings."""
    logs.append({"agent": "JobMatcher", "action": f"Using Gemini + Google Search to find '{target_role}' jobs..."})

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    client = genai.Client(api_key=api_key)

    skills = combined_profile.get("primary_skills", [])
    skills_text = ", ".join(skills[:8]) if skills else "general software engineering"

    prompt = f"""Find 5 real, currently open job listings for the role "{target_role}".
The candidate has these skills: {skills_text}.

For each job, return:
- title: The exact job title
- company_type: The company name
- location: City, State or "Remote"
- match_percentage: A score 0-100 estimating how well this job matches the candidate's skills
- reason_for_fit: 1-2 sentences explaining why this job is a good fit for this candidate
- search_keywords: A direct URL to the job posting or application page (MUST be a real, working URL)

Return ONLY a valid JSON object with a single key "jobs" containing an array of job objects.
Do not include markdown formatting or code fences."""

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                tools=[{"google_search": {}}]
            )
        )

        text = response.text.strip()
        # Remove markdown code fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        if text.startswith("json"):
            text = text[4:]

        import re
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            parsed = json.loads(json_match.group(0))
            jobs = parsed.get("jobs", [])
            # Normalize field names
            normalized = []
            for j in jobs:
                normalized.append({
                    "title": j.get("title", "Unknown Title"),
                    "company_type": j.get("company_type") or j.get("company", "Unknown Company"),
                    "location": j.get("location", "Remote"),
                    "match_percentage": j.get("match_percentage", 75),
                    "reason_for_fit": j.get("reason_for_fit") or j.get("description", ""),
                    "search_keywords": j.get("search_keywords") or j.get("url", ""),
                })
            logs.append({"agent": "JobMatcher", "action": f"✅ Found {len(normalized)} jobs via Gemini Search."})
            return normalized
        else:
            logs.append({"agent": "JobMatcher", "action": "Could not parse Gemini response as JSON."})
            return []
    except Exception as e:
        logs.append({"agent": "JobMatcher", "action": f"Gemini fallback error: {str(e)}"})
        return []


async def job_agent_node(state: AgentState) -> dict:
    """
    LangGraph node: Searches for actual jobs based on career analysis.
    Uses JSearch API first, falls back to Gemini + Google Search.
    """
    logs = list(state.get("agent_logs", []))
    logs.append({"agent": "JobMatcher", "action": "Searching for tailored job listings..."})

    target_role = _extract_target_role(state)
    logs.append({"agent": "JobMatcher", "action": f"Target role: {target_role}"})

    combined_profile = state.get("combined_profile", {}) or {}
    rapid_api_key = os.getenv("RAPID_API_KEY")
    jobs = []

    # 1. Try JSearch (RapidAPI)
    if rapid_api_key:
        jobs = await _search_jsearch(target_role, rapid_api_key, logs)

    # 2. Fallback to Gemini + Google Search
    if not jobs:
        jobs = await _search_gemini_fallback(target_role, combined_profile, logs)

    if not jobs:
        logs.append({"agent": "JobMatcher", "action": "⚠️ No jobs found from any source."})

    return {
        "job_recommendations": jobs,
        "agent_logs": logs,
        "completed_agents": list(state.get("completed_agents", [])) + ["jobs"],
    }
