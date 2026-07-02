"""
Orchestrator for the Multi-Agent System
"""
from langgraph.graph import StateGraph, END
from agents.state import AgentState
from agents.profile_agent import profile_agent_node
from agents.career_agent import career_agent_node
from agents.resume_agent import resume_agent_node
from agents.job_agent import job_agent_node
from agents.interview_agent import interview_agent_node

# Create the full career intelligence graph
workflow = StateGraph(AgentState)

workflow.add_node("profile", profile_agent_node)
workflow.add_node("career", career_agent_node)
workflow.add_node("resume", resume_agent_node)
workflow.add_node("jobs", job_agent_node)
workflow.add_node("interview", interview_agent_node)

workflow.set_entry_point("profile")
workflow.add_edge("profile", "career")
workflow.add_edge("career", "resume")
workflow.add_edge("resume", "jobs")
workflow.add_edge("jobs", "interview")
workflow.add_edge("interview", END)

career_intelligence_graph = workflow.compile()

# Create a quick graph for just fetching GitHub profile
quick_workflow = StateGraph(AgentState)
quick_workflow.add_node("profile", profile_agent_node)
quick_workflow.set_entry_point("profile")
quick_workflow.add_edge("profile", END)

quick_profile_graph = quick_workflow.compile()
