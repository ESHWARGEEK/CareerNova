"""
Roadmap Agent
=============
Generates a personalized Interview Preparation Roadmap based on profile and target company.
"""

import os
import json
from google import genai
from google.genai import types as genai_types

async def roadmap_agent_node(state: dict) -> dict:
    logs = list(state.get("agent_logs", []))
    target_company = state.get("target_company", "Unknown")
    combined_profile = state.get("combined_profile", {}) or {}
    
    logs.append({"agent": "Roadmap", "action": f"Generating a personalized interview roadmap for {target_company}..."})
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    client = genai.Client(api_key=api_key)
    
    skills = combined_profile.get("primary_skills", [])
    skills_text = ", ".join(skills[:8]) if skills else "general programming"
    experience_level = combined_profile.get("experience_level", "Junior")
    
    prompt = f"""You are an expert technical recruiter and career coach.
Create a 4-week personalized interview preparation roadmap for a {experience_level} candidate aiming for a Software Engineering role at {target_company}.
The candidate's current skills include: {skills_text}.

Create a structured roadmap breaking down the preparation by weeks.
For each week (1 to 4), provide:
- week_number: integer
- title: A short focus for the week (e.g., "Data Structures Deep Dive")
- milestones: An array of 3-4 specific, actionable milestones to complete that week.
- focus_areas: An array of 2-3 topics (e.g., ["Dynamic Programming", "System Design Basics"])

Return ONLY a valid JSON object with a single key "roadmap" containing an array of weekly objects.
Do not include markdown formatting or code fences."""

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "roadmap": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "week_number": {"type": "INTEGER"},
                                    "title": {"type": "STRING"},
                                    "milestones": {"type": "ARRAY", "items": {"type": "STRING"}},
                                    "focus_areas": {"type": "ARRAY", "items": {"type": "STRING"}}
                                }
                            }
                        }
                    }
                }
            )
        )
        
        result = json.loads(response.text)
        roadmap = result.get("roadmap", [])
        
        logs.append({"agent": "Roadmap", "action": f"✅ Generated a {len(roadmap)}-week preparation roadmap."})
        
        return {
            "interview_roadmap": roadmap,
            "agent_logs": logs
        }
            
    except Exception as e:
        logs.append({"agent": "Roadmap", "action": f"Error generating roadmap: {str(e)}"})
        return {"interview_roadmap": [], "agent_logs": logs}
