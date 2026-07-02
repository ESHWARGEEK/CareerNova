"""
Core Subjects Agent
===================
Fetches frequently asked Core CS Subjects questions (OS, DBMS, CN, OOP) for a target company.
"""

import os
import json
from google import genai
from google.genai import types as genai_types

async def core_subjects_agent_node(state: dict) -> dict:
    logs = list(state.get("agent_logs", []))
    target_company = state.get("target_company", "Unknown")
    
    logs.append({"agent": "CoreSubjects", "action": f"Searching for Core CS Subject questions at {target_company}..."})
    
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    client = genai.Client(api_key=api_key)
    
    prompt = f"""Find 5-8 frequently asked Core Computer Science subject questions for {target_company}.
Focus on Operating Systems (OS), Database Management Systems (DBMS), Computer Networks (CN), and Object-Oriented Programming (OOP).
Use Google Search grounding to find real questions asked in interviews.

For each question, return:
- subject: One of "OS", "DBMS", "CN", or "OOP"
- question: The actual question text
- topics: An array of 1-3 specific topics (e.g., ["Deadlock", "Semaphores"])
- answer_hint: A brief 1-2 sentence hint or key concept for the answer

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
            logs.append({"agent": "CoreSubjects", "action": f"✅ Found {len(questions)} Core Subject questions."})
            return {
                "core_subjects_questions": questions,
                "agent_logs": logs
            }
        else:
            logs.append({"agent": "CoreSubjects", "action": "Could not parse Gemini response as JSON."})
            return {"core_subjects_questions": [], "agent_logs": logs}
            
    except Exception as e:
        logs.append({"agent": "CoreSubjects", "action": f"Error finding Core Subjects questions: {str(e)}"})
        return {"core_subjects_questions": [], "agent_logs": logs}
