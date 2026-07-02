"""
DSA Questions Agent
===================
Fetches frequently asked Data Structures and Algorithms questions for a target company.
"""

import os
import json
from google import genai
from google.genai import types as genai_types

async def dsa_agent_node(state: dict) -> dict:
    logs = list(state.get("agent_logs", []))
    target_company = state.get("target_company", "Unknown")
    
    logs.append({"agent": "DSA", "action": f"Searching for frequently asked DSA questions at {target_company}..."})
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    client = genai.Client(api_key=api_key)
    
    prompt = f"""Find 5-7 frequently asked Data Structures and Algorithms (DSA) interview questions for {target_company}.
Use Google Search grounding to find real questions from LeetCode Discuss, GeeksforGeeks, or similar platforms.

For each question, return:
- title: The name of the problem (e.g., "Two Sum")
- topic: The primary data structure or algorithm involved (e.g., "Arrays", "Dynamic Programming")
- difficulty: "Easy", "Medium", or "Hard"
- frequency: A brief note on frequency (e.g., "Asked 5 times in last 6 months")
- url: A direct URL to practice the problem (e.g., on LeetCode or GeeksforGeeks)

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
            logs.append({"agent": "DSA", "action": f"✅ Found {len(questions)} DSA questions."})
            return {
                "dsa_questions": questions,
                "agent_logs": logs
            }
        else:
            logs.append({"agent": "DSA", "action": "Could not parse Gemini response as JSON."})
            return {"dsa_questions": [], "agent_logs": logs}
            
    except Exception as e:
        logs.append({"agent": "DSA", "action": f"Error finding DSA questions: {str(e)}"})
        return {"dsa_questions": [], "agent_logs": logs}
