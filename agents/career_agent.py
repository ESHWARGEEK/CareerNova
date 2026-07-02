"""
Career Advisor Agent
=====================
Analyzes the combined profile data and provides career intelligence:
- Skills gap analysis
- Career trajectory recommendations
- Industry fit scoring
- Personalized learning paths
"""

import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.state import AgentState


CAREER_AGENT_SYSTEM_PROMPT = """You are an Expert Career Advisor Agent. You analyze a professional's 
combined GitHub and LinkedIn profile to provide actionable career intelligence.

Your analysis should include:
1. **Skills Assessment**: Rate their current skill levels based on evidence from GitHub repos and LinkedIn experience
2. **Career Trajectory**: Where they are now and 3 possible career paths forward
3. **Skills Gap Analysis**: What skills they need to acquire for each path
4. **Industry Fit**: Which industries/sectors best match their profile
5. **Learning Roadmap**: Specific courses, certifications, and projects to pursue
6. **Market Positioning**: How competitive they are in the current market

Return your analysis as a JSON object with these keys:
- current_level: Their estimated experience level
- career_paths: Array of 3 career path objects, each with:
  - role: Target role title
  - fit_score: 0-100 how well they match
  - salary_range: Estimated salary range
  - market_demand: "High", "Medium", or "Low"
  - skills_needed: List of skills to acquire
  - timeline: Estimated time to reach this role
  - action_items: 3 specific things to do
- skills_assessment: Object with skill categories and ratings (1-10)
- top_strengths: List of 5 key strengths
- critical_gaps: List of 3 most important skill gaps
- learning_path: Ordered list of 5 learning recommendations with:
  - skill: What to learn
  - resource: Specific course/book/platform
  - priority: "High", "Medium", "Low"
  - estimated_time: Time to learn
- market_competitiveness: Score 0-100 with explanation
"""


async def career_agent_node(state: AgentState) -> dict:
    """
    LangGraph node: Analyzes combined profile and generates career intelligence.
    """
    logs = list(state.get("agent_logs", []))
    logs.append({"agent": "CareerAdvisor", "action": "Starting career analysis..."})
    
    combined_profile = state.get("combined_profile", {})
    resume_text = state.get("resume_text", "")
    github_repos = state.get("github_repos") or []
    if not isinstance(github_repos, list):
        github_repos = [github_repos]
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
    )
    
    prompt = f"""Analyze this professional profile and provide comprehensive career advice.

Combined Profile:
{json.dumps(combined_profile, indent=2, default=str)}

{"Resume Text:" + chr(10) + resume_text[:3000] if resume_text else "No resume text available."}

GitHub Repos Summary:
{json.dumps(github_repos[:10], indent=2, default=str)}

Provide your career analysis following the schema described in your system prompt.
Return ONLY the JSON object, no markdown formatting."""

    logs.append({"agent": "CareerAdvisor", "action": "Analyzing career paths and skill gaps..."})
    
    response = await llm.ainvoke([
        SystemMessage(content=CAREER_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ])
    
    career_analysis = {}
    try:
        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        if text.startswith("json"):
            text = text[4:]
        career_analysis = json.loads(text.strip())
    except (json.JSONDecodeError, Exception):
        career_analysis = {"raw_analysis": response.content}
    
    logs.append({"agent": "CareerAdvisor", "action": f"? Identified {len(career_analysis.get('career_paths', []))} career paths."})
    
    return {
        "career_analysis": career_analysis,
        "agent_logs": logs,
        "completed_agents": list(state.get("completed_agents", [])) + ["career"],
    }
