"""
System Design Agent
===================
Fetches frequently asked System Design questions for a target company.
"""

import os
import json
from google import genai
from google.genai import types as genai_types

async def system_design_agent_node(state: dict) -> dict:
    logs = list(state.get("agent_logs", []))
    target_company = state.get("target_company", "Unknown")
    
    logs.append({"agent": "SystemDesign", "action": f"Searching for System Design questions at {target_company}..."})
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    client = genai.Client(api_key=api_key)
    
    prompt = f"""Find 3-5 frequently asked System Design interview questions for {target_company}.
Use Google Search grounding to find real questions from engineering blogs, LeetCode Discuss, or similar platforms.

For each question, return:
- title: The name of the system to design (e.g., "Design Twitter", "Design a URL Shortener")
- difficulty: "Medium", "Hard", or "Very Hard"
- key_concepts: An array of 2-4 key concepts involved (e.g., ["Load Balancing", "Caching", "Sharding"])
- reference_url: A direct URL to a good resource explaining this design (e.g., a blog post or video link)

Return ONLY a valid JSON object with a single key "questions" containing an array of question objects.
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
            questions = parsed.get("questions", [])
            logs.append({"agent": "SystemDesign", "action": f"✅ Found {len(questions)} System Design questions."})
            return {
                "system_design_questions": questions,
                "agent_logs": logs
            }
        else:
            logs.append({"agent": "SystemDesign", "action": "Could not parse Gemini response as JSON."})
            return {"system_design_questions": [], "agent_logs": logs}
            
    except Exception as e:
        logs.append({"agent": "SystemDesign", "action": f"Error finding System Design questions: {str(e)}"})
        return {"system_design_questions": [], "agent_logs": logs}
