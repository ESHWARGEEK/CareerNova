import os
import json
import sys
from typing import Dict, Any
from contextlib import AsyncExitStack

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from agents.state import AgentState

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROFILE_AGENT_SYSTEM_PROMPT = """You are a Professional Profile Analyzer Agent. Your job is to analyze 
raw data from GitHub and LinkedIn profiles and create a comprehensive, unified professional profile.

When given profile data, you should:
1. Identify the person's core technical skills from their GitHub repos and languages
2. Extract their professional experience and career trajectory from LinkedIn
3. Identify notable projects, contributions, and open-source work
4. Assess their expertise level in different technologies
5. Note any gaps or inconsistencies between their GitHub activity and LinkedIn profile

Return your analysis as a structured JSON object with these keys:
- name: Full name
- headline: Professional headline
- location: Location
- primary_skills: List of top technical skills (from both sources)
- experience_level: "Junior", "Mid-Level", "Senior", or "Lead/Principal"
- github_highlights: Key takeaways from GitHub profile
- linkedin_highlights: Key takeaways from LinkedIn profile
- tech_stack: Categorized list of technologies (languages, frameworks, tools)
- notable_projects: Top 3-5 projects worth highlighting
- strengths: List of professional strengths
- areas_to_develop: Skills/areas that could be improved
- career_focus: Primary career domain/focus area
- profile_completeness_score: 0-100 score on how complete their online presence is
"""

async def _call_mcp_tool(server_script: str, tool_name: str, arguments: dict) -> str:
    """Helper to call a single MCP tool."""
    python_exe = sys.executable
    server_params = StdioServerParameters(
        command=python_exe,
        args=[server_script]
    )
    async with AsyncExitStack() as stack:
        read, write = await stack.enter_async_context(stdio_client(server_params))
        session = await stack.enter_async_context(ClientSession(read, write))
        await session.initialize()
        
        result = await session.call_tool(tool_name, arguments=arguments)
        
        if result.isError:
            return f"Error: {result.content[0].text}"
        return result.content[0].text

async def profile_agent_node(state: AgentState) -> dict:
    """
    LangGraph node: Fetches and analyzes profile data from GitHub and LinkedIn MCP servers.
    """
    logs = list(state.get("agent_logs", []))
    github_data = None
    linkedin_data = None
    
    github_server_path = os.path.join(os.getcwd(), "mcp_servers", "github_server.py")
    linkedin_server_path = os.path.join(os.getcwd(), "mcp_servers", "linkedin_server.py")
    
    # Fetch GitHub data via MCP
    username = state.get("github_username")
    if username:
        logs.append({"agent": "ProfileAnalyzer", "action": f"Fetching GitHub profile for @{username} via MCP..."})
        try:
            profile_json = await _call_mcp_tool(github_server_path, "get_user_profile", {"username": username})
            repos_json = await _call_mcp_tool(github_server_path, "get_user_repos", {"username": username, "max_repos": 10})
            contributions_json = await _call_mcp_tool(github_server_path, "get_user_contributions", {"username": username})
            
            github_data = {
                "profile": json.loads(profile_json) if not profile_json.startswith("Error") else None,
                "repos": json.loads(repos_json) if not repos_json.startswith("Error") else None,
                "contributions": json.loads(contributions_json) if not contributions_json.startswith("Error") else None,
            }
            logs.append({"agent": "ProfileAnalyzer", "action": "GitHub profile data extracted via MCP."})
        except Exception as e:
            logs.append({"agent": "ProfileAnalyzer", "action": f"GitHub MCP error: {str(e)}"})
            github_data = {"error": str(e)}
    
    # Fetch LinkedIn data via MCP
    linkedin_input = state.get("linkedin_input")
    linkedin_type = state.get("linkedin_input_type", "text")
    if linkedin_input:
        logs.append({"agent": "ProfileAnalyzer", "action": f"Processing LinkedIn profile ({linkedin_type}) via MCP..."})
        try:
            if linkedin_type == "url":
                result_json = await _call_mcp_tool(linkedin_server_path, "extract_profile_from_url", {"linkedin_url": linkedin_input})
            else:
                result_json = await _call_mcp_tool(linkedin_server_path, "extract_profile_from_text", {"profile_text": linkedin_input})
            
            linkedin_data = json.loads(result_json) if not result_json.startswith("Error") else {"error": result_json}
            if linkedin_data.get("error"):
                logs.append({"agent": "ProfileAnalyzer", "action": f"LinkedIn retrieval issue: {linkedin_data['error']}"})
            else:
                logs.append({"agent": "ProfileAnalyzer", "action": "LinkedIn profile data extracted via MCP."})
        except Exception as e:
            logs.append({"agent": "ProfileAnalyzer", "action": f"LinkedIn MCP error: {str(e)}"})
            linkedin_data = {"error": str(e)}
    
    # Use Gemini to create combined analysis
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=api_key,
    )
    
    logs.append({"agent": "ProfileAnalyzer", "action": "Analyzing combined profile with AI..."})
    
    analysis_prompt = f"""Analyze the following profile data and create a comprehensive professional profile.

GitHub Data:
{json.dumps(github_data, indent=2, default=str) if github_data else "No GitHub data available."}

LinkedIn Data:
{json.dumps(linkedin_data, indent=2, default=str) if linkedin_data else "No LinkedIn data available."}

{PROFILE_AGENT_SYSTEM_PROMPT}

Return ONLY the JSON object, no markdown formatting."""

    response = await llm.ainvoke([
        SystemMessage(content=PROFILE_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=analysis_prompt),
    ])
    
    # Parse the LLM response
    combined = {}
    try:
        text = response.content.strip()
        # Remove markdown code fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]
        if text.startswith("json"):
            text = text[4:]
        combined = json.loads(text.strip())
    except (json.JSONDecodeError, Exception):
        combined = {
            "raw_analysis": response.content,
            "github_data_available": github_data is not None,
            "linkedin_data_available": linkedin_data is not None,
        }
    
    logs.append({"agent": "ProfileAnalyzer", "action": "? Profile analysis complete."})
    
    return {
        "github_profile": github_data.get("profile") if isinstance(github_data, dict) else None,
        "github_repos": github_data.get("repos") if isinstance(github_data, dict) else None,
        "github_contributions": github_data.get("contributions") if isinstance(github_data, dict) else None,
        "linkedin_profile": linkedin_data,
        "combined_profile": combined,
        "agent_logs": logs,
        "completed_agents": list(state.get("completed_agents", [])) + ["profile"],
    }
