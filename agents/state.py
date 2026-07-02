"""
Shared State for CareerNova Multi-Agent System
================================================
Defines the TypedDict state that flows through the LangGraph orchestrator.
All agents read from and write to this shared state.
"""

from typing import TypedDict, Optional, List, Dict, Any, Annotated
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    Shared state across all agents in the CareerNova multi-agent system.
    """
    # Core conversation messages (supports LangGraph message accumulation)
    messages: Annotated[list, add_messages]
    
    # Input data
    github_username: Optional[str]
    linkedin_input: Optional[str]  # URL or pasted text
    linkedin_input_type: Optional[str]  # "url" or "text"
    resume_text: Optional[str]
    
    # Profile data (populated by Profile Agent)
    github_profile: Optional[Dict[str, Any]]
    github_repos: Optional[List[Dict[str, Any]]]
    github_contributions: Optional[Dict[str, Any]]
    linkedin_profile: Optional[Dict[str, Any]]
    
    # Combined intelligence (populated by agents)
    combined_profile: Optional[Dict[str, Any]]
    career_analysis: Optional[Dict[str, Any]]
    resume_recommendations: Optional[Dict[str, Any]]
    job_recommendations: Optional[List[Dict[str, Any]]]
    interview_prep: Optional[Dict[str, Any]]
    
    # Orchestrator control
    next_agent: Optional[str]
    completed_agents: List[str]
    agent_logs: List[Dict[str, str]]  # Activity log entries for UI streaming
    
    # Final output
    final_report: Optional[Dict[str, Any]]
