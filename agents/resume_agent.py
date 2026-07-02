"""
Resume Optimizer Agent
=======================
Analyzes a resume against GitHub projects and LinkedIn experience to find
enhancement opportunities. Generates ATS-optimized suggestions.
"""

import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.state import AgentState


RESUME_AGENT_SYSTEM_PROMPT = """You are an Expert Resume Optimizer Agent. You compare a candidate's resume 
with their actual GitHub projects and LinkedIn profile to find improvement opportunities.

Your analysis should:
1. Identify GitHub projects that should be highlighted on the resume but are missing
2. Find LinkedIn experience/skills that could strengthen the resume
3. Suggest ATS-optimized rewrites for key sections
4. Recommend keyword additions based on industry standards
5. Rate the resume's current effectiveness

Return your analysis as a JSON object with these keys:
- overall_score: 0-100 current resume effectiveness
- missing_github_projects: List of GitHub projects that should be on the resume, each with:
  - project_name: Name of the repo
  - why_include: Why it should be added
  - suggested_bullet: How to describe it on the resume
- linkedin_enhancements: Skills/experience from LinkedIn missing from resume
- keyword_suggestions: Industry keywords to add
- section_rewrites: Array of suggested rewrites, each with:
  - section: Which section (Summary, Experience, Skills, etc.)
  - current: What's currently there (or "missing")
  - suggested: Improved version
  - reason: Why this is better
- ats_tips: List of 3-5 ATS optimization tips specific to this resume
- priority_actions: Top 3 things to fix immediately
"""


async def resume_agent_node(state: AgentState) -> dict:
    """
    LangGraph node: Optimizes resume using GitHub and LinkedIn profile data.
    """
    logs = list(state.get("agent_logs", []))
    logs.append({"agent": "ResumeOptimizer", "action": "Starting resume optimization..."})
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
    )
    
    resume_text = state.get("resume_text", "")
    github_repos = state.get("github_repos") or []
    if not isinstance(github_repos, list):
        github_repos = [github_repos]
    linkedin_profile = state.get("linkedin_profile", {})
    combined_profile = state.get("combined_profile", {})
    
    prompt = f"""Compare this resume against the candidate's GitHub and LinkedIn profiles.
Find enhancement opportunities and suggest ATS-optimized improvements.

Resume Text:
{resume_text[:4000] if resume_text else "No resume text provided. Analyze based on profile data only and suggest what a resume should include."}

GitHub Repositories:
{json.dumps(github_repos[:15], indent=2, default=str)}

LinkedIn Profile:
{json.dumps(linkedin_profile, indent=2, default=str)}

Combined Profile Analysis:
{json.dumps(combined_profile, indent=2, default=str)}

Return ONLY the JSON object following your system prompt schema, no markdown formatting."""

    logs.append({"agent": "ResumeOptimizer", "action": "Cross-referencing resume with GitHub projects..."})
    
    response = await llm.ainvoke([
        SystemMessage(content=RESUME_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ])
    
    recommendations = {}
    try:
        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        if text.startswith("json"):
            text = text[4:]
        recommendations = json.loads(text.strip())
    except (json.JSONDecodeError, Exception):
        recommendations = {"raw_analysis": response.content}
    
    logs.append({"agent": "ResumeOptimizer", "action": f"? Found {len(recommendations.get('missing_github_projects', []))} GitHub projects to add."})
    
    return {
        "resume_recommendations": recommendations,
        "agent_logs": logs,
        "completed_agents": list(state.get("completed_agents", [])) + ["resume"],
    }
