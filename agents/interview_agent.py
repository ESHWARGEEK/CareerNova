"""
Interview Coach Agent
======================
Generates targeted interview questions and preparation materials
based on the user's GitHub projects and LinkedIn experience.
"""

import os
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.state import AgentState


INTERVIEW_AGENT_SYSTEM_PROMPT = """You are an Expert Interview Coach Agent. You create personalized 
interview preparation materials based on a candidate's actual GitHub projects and LinkedIn experience.

Your prep materials should:
1. Generate questions based on technologies used in their GitHub repos
2. Create behavioral questions based on their LinkedIn experience
3. Prepare them for technical deep-dives on their actual projects
4. Include system design questions appropriate to their level
5. Provide model answers they can customize

Return your analysis as a JSON object with these keys:
- technical_questions: Array of 5 technical questions based on their GitHub repos, each with:
  - question: The interview question
  - based_on: Which repo/project this relates to
  - difficulty: "Easy", "Medium", "Hard"
  - model_answer_outline: Key points to cover
  - follow_up: A likely follow-up question
- behavioral_questions: Array of 5 behavioral questions based on LinkedIn experience, each with:
  - question: The STAR-format behavioral question
  - based_on: Which experience this relates to
  - key_points: What to emphasize in the answer
  - star_framework: Situation, Task, Action, Result outline
- system_design_questions: Array of 2 system design questions appropriate to their level, each with:
  - question: The design question
  - why_relevant: Why this is relevant to their background
  - key_concepts: Concepts they should demonstrate
  - approach_outline: Step-by-step approach
- preparation_tips: List of 5 personalized preparation tips
- weak_areas: Areas where they might struggle and how to prepare
"""


async def interview_agent_node(state: AgentState) -> dict:
    """
    LangGraph node: Generates personalized interview prep based on profiles.
    """
    logs = list(state.get("agent_logs", []))
    logs.append({"agent": "InterviewCoach", "action": "Preparing personalized interview materials..."})
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
    )
    
    combined_profile = state.get("combined_profile", {})
    github_repos = state.get("github_repos") or []
    if not isinstance(github_repos, list):
        github_repos = [github_repos]
    linkedin_profile = state.get("linkedin_profile", {})
    career_analysis = state.get("career_analysis", {})
    
    prompt = f"""Create personalized interview preparation materials for this candidate.

Combined Profile:
{json.dumps(combined_profile, indent=2, default=str)}

GitHub Projects (for technical questions):
{json.dumps(github_repos[:10], indent=2, default=str)}

LinkedIn Profile (for behavioral questions):
{json.dumps(linkedin_profile, indent=2, default=str)}

Career Analysis:
{json.dumps(career_analysis, indent=2, default=str)}

Return ONLY the JSON object following your system prompt schema, no markdown formatting."""

    logs.append({"agent": "InterviewCoach", "action": "Generating technical questions from GitHub projects..."})
    
    response = await llm.ainvoke([
        SystemMessage(content=INTERVIEW_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ])
    
    prep = {}
    try:
        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        if text.startswith("json"):
            text = text[4:]
        prep = json.loads(text.strip())
    except (json.JSONDecodeError, Exception):
        prep = {"raw_analysis": response.content}
    
    logs.append({"agent": "InterviewCoach", "action": f"? Generated {len(prep.get('technical_questions', []))} technical + {len(prep.get('behavioral_questions', []))} behavioral questions."})
    
    return {
        "interview_prep": prep,
        "agent_logs": logs,
        "completed_agents": list(state.get("completed_agents", [])) + ["interview"],
    }
