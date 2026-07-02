import os
import io
import json
import asyncio
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, UploadFile, File, Form, Request, WebSocket, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import httpx
import websockets
from dotenv import load_dotenv

from google import genai
from google.genai import types

from pypdf import PdfReader
import docx

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
client = genai.Client(api_key=api_key)

# Helper function to extract text
def get_text_from_file(file_bytes: bytes, filename: str, content_type: str) -> str:
    if content_type == 'application/pdf' or filename.endswith('.pdf'):
        reader = PdfReader(io.BytesIO(file_bytes))
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    elif content_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' or filename.endswith('.docx'):
        doc = docx.Document(io.BytesIO(file_bytes))
        return "\n".join([para.text for para in doc.paragraphs])
    else:
        # Assume text
        return file_bytes.decode('utf-8', errors='ignore')

# ---------------------------------------------------------------------------
# WebSocket Proxy for Live API
# ---------------------------------------------------------------------------
@app.websocket("/api/gemini/{path:path}")
async def gemini_websocket_proxy(websocket: WebSocket, path: str):
    await websocket.accept()
    query_string = str(websocket.query_params)
    
    import re
    if "key=" in query_string:
        query_string = re.sub(r"key=[^&]*", f"key={api_key}", query_string)
    else:
        query_string += f"&key={api_key}" if query_string else f"key={api_key}"
    
    target_url = f"wss://generativelanguage.googleapis.com/{path}?{query_string}"
    
    try:
        async with websockets.connect(target_url) as target_ws:
            async def forward_to_target():
                try:
                    while True:
                        msg = await websocket.receive()
                        if "text" in msg:
                            await target_ws.send(msg["text"])
                        elif "bytes" in msg:
                            await target_ws.send(msg["bytes"])
                        elif msg["type"] == "websocket.disconnect":
                            break
                except Exception as e:
                    print(f"Client to Target WS error: {e}")

            async def forward_to_client():
                try:
                    async for message in target_ws:
                        if isinstance(message, str):
                            await websocket.send_text(message)
                        else:
                            await websocket.send_bytes(message)
                except Exception as e:
                    print(f"Target to Client WS error: {e}")
            
            await asyncio.gather(forward_to_target(), forward_to_client())
    except Exception as e:
        print(f"WebSocket proxy error: {e}")
        await websocket.close()

# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/analyze-resume")
async def analyze_resume(file: UploadFile = File(...)):
    file_bytes = await file.read()
    resume_text = get_text_from_file(file_bytes, file.filename, file.content_type)
    
    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract any text from the resume file.")

    prompt = f"""Analyze the provided resume text and return a comprehensive career analysis. Focus on identifying key strengths, areas for improvement, and suggesting suitable job roles. For each suggested role, provide an estimated salary range, market demand, and future growth outlook. Provide an estimated ATS score. Here is the resume text:

{resume_text}"""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "summary": {"type": "STRING", "description": "A 2-3 sentence professional summary based on the resume."},
                    "atsScore": {"type": "INTEGER", "description": "An estimated Applicant Tracking System (ATS) score from 0 to 100."},
                    "strengths": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "point": {"type": "STRING", "description": "A key strength or skill."},
                                "explanation": {"type": "STRING", "description": "A brief explanation of why this is a strength."}
                            }
                        }
                    },
                    "weaknesses": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "point": {"type": "STRING", "description": "A potential weakness or area for improvement."},
                                "explanation": {"type": "STRING", "description": "A brief explanation and suggestion for improvement."}
                            }
                        }
                    },
                    "suggestedRoles": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "role": {"type": "STRING", "description": "A suggested job role."},
                                "matchPercentage": {"type": "INTEGER", "description": "A percentage match score for this role."},
                                "reasoning": {"type": "STRING", "description": "Reasoning for why this role is a good fit."},
                                "salaryRange": {"type": "STRING", "description": "Estimated annual salary range (e.g. '$80k - $120k') in USD."},
                                "marketDemand": {"type": "STRING", "description": "The current market demand for this role (e.g., 'High', 'Medium', 'Growing')."},
                                "growthOutlook": {"type": "STRING", "description": "A brief phrase describing future growth potential (e.g. '15% growth expected over next decade')."}
                            }
                        }
                    }
                }
            }
        )
    )
    result_data = json.loads(response.text)
    result_data["resume_text"] = resume_text
    return result_data

class RoadmapRequest(BaseModel):
    careerPath: dict
    resumeSummary: str

@app.post("/api/career-roadmap")
async def career_roadmap(req: RoadmapRequest):
    prompt = f'Create a detailed, step-by-step career roadmap for a person with the following summary: "{req.resumeSummary}" who wants to become a {req.careerPath.get("role")}. The roadmap should have 3-5 stages, from beginner to advanced. For each stage, provide a description, a comprehensive list of specific technical and soft skills to master, practical project ideas, and recommended resources (like online courses, books, or tools).'
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "roadmap": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "stage": {"type": "STRING"},
                                "description": {"type": "STRING"},
                                "skillsToLearn": {"type": "ARRAY", "items": {"type": "STRING"}},
                                "projectIdeas": {"type": "ARRAY", "items": {"type": "STRING"}},
                                "resources": {"type": "ARRAY", "items": {"type": "STRING"}}
                            }
                        }
                    }
                }
            }
        )
    )
    return json.loads(response.text)

class ResumeTextRequest(BaseModel):
    resumeText: str

@app.post("/api/resume-suggestions")
async def resume_suggestions(req: ResumeTextRequest):
    prompt = f"Analyze the following resume text and provide 3-5 specific, actionable suggestions for improvement. For each suggestion, provide the original text snippet, the suggested change, and a brief explanation of why the change is beneficial. Focus on clarity, impact, and keyword optimization.\n\nResume Text:\n{req.resumeText}"
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "suggestions": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "originalText": {"type": "STRING"},
                                "suggestedChange": {"type": "STRING"},
                                "explanation": {"type": "STRING"}
                            }
                        }
                    }
                }
            }
        )
    )
    return json.loads(response.text)

@app.post("/api/ats-score")
async def ats_score(req: ResumeTextRequest):
    prompt = f"Based on the provided resume text, calculate an estimated Applicant Tracking System (ATS) score from 0 to 100.\n\nResume Text:\n{req.resumeText}"
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "atsScore": {"type": "INTEGER"}
                }
            }
        )
    )
    return json.loads(response.text)

class JobSearchRequest(BaseModel):
    role: str
    location: str
    resumeSummary: str

@app.post("/api/job-listings")
async def job_listings(req: JobSearchRequest):
    prompt = f"""You are a helpful job search assistant. Based on the following resume summary, find up to 5 recent and relevant job listings for a "{req.role}" in or near "{req.location}".

    Resume Summary: "{req.resumeSummary}"

    Return ONLY a valid JSON object with a single key "jobs". The value of "jobs" must be an array of job objects.
    Each job object must have the following keys: "title", "company", "location", "description", and "url".
    Ensure the URL is a direct and valid link to the job posting. Do not include any text, commentary, or markdown formatting outside of the JSON object."""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}]
        )
    )
    
    try:
        text = response.text.strip()
        import re
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            return JSONResponse(content={"listings": json.loads(json_match.group(0)).get("jobs", [])})
        else:
            return JSONResponse(content={"listings": []})
    except Exception as e:
        return JSONResponse(content={"listings": []})

@app.get("/api/job-search-agent")
async def job_search_agent(mission: str, resumeSummary: str):
    prompt = f"""You are an autonomous AI agent powered by the MCP (Mission, Capabilities, Plan) framework. Your task is to find job opportunities.

**Mission:** {mission}
**Capabilities:** The candidate has the following background: "{resumeSummary}"

First, create a step-by-step **Plan** to achieve the mission. The plan should be a numbered list. Output the plan inside <plan> XML tags.

Second, execute the plan. As you work, provide your thought process and actions as a log. Output each log entry inside <log> XML tags.

Finally, after executing the plan, use your search tools to find up to 5 relevant job listings. Output the final list as a single JSON object inside <jobs> XML tags. The JSON object must have a key "jobs" which is an array of objects, each with "title", "company", "location", "description", and "url".

Start now."""

    async def event_generator():
        response_stream = client.models.generate_content_stream(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[{"google_search": {}}]
            )
        )
        for chunk in response_stream:
            yield f"data: {json.dumps({'text': chunk.text})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

class InterviewTurn(BaseModel):
    speaker: str
    text: str

class InterviewFeedbackRequest(BaseModel):
    transcript: List[InterviewTurn]

@app.post("/api/interview-feedback")
async def interview_feedback(req: InterviewFeedbackRequest):
    formatted_transcript = "\n".join([f"{'Interviewer' if turn.speaker == 'model' else 'Candidate'}: {turn.text}" for turn in req.transcript])
    
    prompt = f"""You are an expert career coach. Analyze the following mock interview transcript. Provide a detailed performance report.
    - clarityScore: Score from 0-100 on the candidate's clarity and conciseness.
    - clarityFeedback: Feedback on clarity.
    - relevanceScore: Score from 0-100 on how relevant the answers were to the questions.
    - relevanceFeedback: Feedback on relevance.
    - confidenceScore: Score from 0-100 based on word choice and confidence.
    - confidenceFeedback: Feedback on confidence.
    - starMethodAdherence: Analyze if the candidate used the STAR (Situation, Task, Action, Result) method for behavioral questions. Provide a score from 0-100 and feedback.
    - relevantKeywordsUsed: Identify and list up to 5 key industry/role-specific keywords used by the candidate.
    - fillerWordCount: Count the approximate number of filler words (e.g., "um", "uh", "like", "you know").
    - sentiment: Analyze the overall sentiment of the candidate's responses ('Positive', 'Neutral', or 'Negative').
    - overallFeedback: A summary of the performance.
    - exampleImprovements: Provide 2 examples from the transcript of the user's answers and a suggestion for how to improve them.

    Transcript:
    ---
    {formatted_transcript}
    ---"""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "feedback": {
                        "type": "OBJECT",
                        "properties": {
                            "clarityScore": {"type": "INTEGER"},
                            "clarityFeedback": {"type": "STRING"},
                            "relevanceScore": {"type": "INTEGER"},
                            "relevanceFeedback": {"type": "STRING"},
                            "confidenceScore": {"type": "INTEGER"},
                            "confidenceFeedback": {"type": "STRING"},
                            "starMethodAdherence": {
                                "type": "OBJECT",
                                "properties": {
                                    "score": {"type": "INTEGER"},
                                    "feedback": {"type": "STRING"}
                                }
                            },
                            "relevantKeywordsUsed": {"type": "ARRAY", "items": {"type": "STRING"}},
                            "fillerWordCount": {"type": "INTEGER"},
                            "sentiment": {"type": "STRING"},
                            "overallFeedback": {"type": "STRING"},
                            "exampleImprovements": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "userAnswer": {"type": "STRING"},
                                        "suggestion": {"type": "STRING"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        )
    )
    return json.loads(response.text)

@app.post("/api/structure-resume")
async def structure_resume(req: ResumeTextRequest):
    prompt = f"Parse the following resume text into a structured JSON object. Identify the candidate's name, contact information (email, phone, LinkedIn, location), professional summary, work experience, education, key skills, projects, certifications, and languages. For work experience, list each job with the company, role, dates, and a list of bullet points for the description.\n\nResume Text:\n{req.resumeText}"
    
    schema = {
        "type": "OBJECT",
        "properties": {
            "name": {"type": "STRING"},
            "email": {"type": "STRING"},
            "phone": {"type": "STRING"},
            "linkedin": {"type": "STRING"},
            "location": {"type": "STRING"},
            "summary": {"type": "STRING"},
            "experience": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "company": {"type": "STRING"},
                        "role": {"type": "STRING"},
                        "dates": {"type": "STRING"},
                        "description": {"type": "ARRAY", "items": {"type": "STRING"}}
                    }
                }
            },
            "education": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "institution": {"type": "STRING"},
                        "degree": {"type": "STRING"},
                        "dates": {"type": "STRING"}
                    }
                }
            },
            "skills": {"type": "ARRAY", "items": {"type": "STRING"}},
            "projects": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "name": {"type": "STRING"},
                        "description": {"type": "STRING"},
                        "technologies": {"type": "STRING"},
                        "link": {"type": "STRING"}
                    }
                }
            },
            "certifications": {"type": "ARRAY", "items": {"type": "STRING"}},
            "languages": {"type": "ARRAY", "items": {"type": "STRING"}}
        }
    }
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema
        )
    )
    return json.loads(response.text)

class LinkedInConnRequest(BaseModel):
    company: str
    role: str

@app.post("/api/linkedin-connections")
async def linkedin_connections(req: LinkedInConnRequest):
    prompt = f"""You are a professional networking assistant. Your task is to find 5-7 potential professional connections on LinkedIn who work at "{req.company}" in a "{req.role}" or similar/related role.
    Use your search tool to find these individuals.
    Return ONLY a valid JSON object with a single key "connections". The value of "connections" must be an array of connection objects.
    Each connection object must have the following keys:
    - "name": The person's full name.
    - "title": Their current title at the company.
    - "linkedinUrl": The direct LinkedIn profile URL."""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}]
        )
    )
    try:
        text = response.text.strip()
        import re
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            return JSONResponse(content=json.loads(json_match.group(0)))
    except Exception as e:
        return JSONResponse(content={"connections": []})
    return JSONResponse(content={"connections": []})

class NetworkingMessageRequest(BaseModel):
    connection: dict
    goal: str
    resumeSummary: str
    jobDetails: Optional[str] = None

@app.post("/api/craft-networking-message")
async def craft_networking_message(req: NetworkingMessageRequest):
    goalDescription = ''
    if req.goal == 'Informational Interview':
        goalDescription = "request a brief informational interview to learn more about their role and the company culture."
    elif req.goal == 'Referral Request':
        goalDescription = f'ask for a potential referral for the following role: "{req.jobDetails}".'
    else:
        goalDescription = "make a professional connection for potential future opportunities."

    prompt = f"""You are a professional communication coach. Craft a concise, polite, and professional LinkedIn message from a candidate to {req.connection.get('name')}, a {req.connection.get('title')} at {req.connection.get('company')}.
The candidate's background is summarized as: "{req.resumeSummary}"
The candidate's primary goal is to {goalDescription}
The message should:
- Be respectful of their time.
- Briefly introduce the candidate and their background.
- Clearly state the purpose of the message.
- Show genuine interest in the person or company.
- Have a clear and simple call to action.
- Be under 150 words.

Return only the raw text of the message body, with no additional commentary, greetings (like "Hi [Name],"), or sign-offs."""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt
    )
    return {"message": response.text.strip()}

class TrajectoryRequest(BaseModel):
    dreamJob: str
    resumeSummary: str

@app.post("/api/career-trajectory")
async def career_trajectory(req: TrajectoryRequest):
    prompt = f"""You are an expert career strategist. A candidate with the following resume summary wants to achieve their dream job.
    **Resume Summary:** "{req.resumeSummary}"
    **Dream Job:** "{req.dreamJob}"
    Work backward from the dream job to create a realistic, step-by-step career trajectory. The trajectory should consist of 3-5 distinct roles or stages.
    For each step in the trajectory, provide:
    - **role:** The job title for this stage.
    - **duration:** A typical duration for this stage (e.g., "1-2 years").
    - **keyResponsibilities:** A short list of the primary responsibilities.
    - **skillsToAcquire:** A list of critical skills the candidate needs to learn or master during this stage to advance to the next one.
    - **suggestedResources:** A list of 1-2 specific, high-quality online resources (like a course from Coursera or a well-known book) to acquire those skills. Each resource should have a "name" and a valid "url".
    Return the result as a single JSON object."""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "trajectory": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "role": {"type": "STRING"},
                                "duration": {"type": "STRING"},
                                "keyResponsibilities": {"type": "ARRAY", "items": {"type": "STRING"}},
                                "skillsToAcquire": {"type": "ARRAY", "items": {"type": "STRING"}},
                                "suggestedResources": {
                                    "type": "ARRAY",
                                    "items": {
                                        "type": "OBJECT",
                                        "properties": {
                                            "name": {"type": "STRING"},
                                            "url": {"type": "STRING"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        )
    )
    return json.loads(response.text)

class JobFitRequest(BaseModel):
    resumeText: str
    jobDescription: str

@app.post("/api/job-fit")
async def job_fit(req: JobFitRequest):
    prompt = f"""Analyze the provided resume text against the job description. Provide a comprehensive 'Job Fit' analysis.
    - fitScore: A score from 0-100 indicating how well the resume matches the job.
    - matchingSkills: A list of key skills present in both the resume and the job description.
    - skillGaps: A list of important skills mentioned in the job description that are missing from the resume. Explain why each skill is important.
    - actionableSteps: For the top 3 skill gaps, suggest a concrete, actionable step the candidate can take to learn that skill.
    - overallVerdict: A 2-3 sentence summary of the candidate's suitability for the role and key recommendations.
    
    Resume Text:
    ---
    {req.resumeText}
    ---
    Job Description:
    ---
    {req.jobDescription}
    ---"""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "fitScore": {"type": "INTEGER"},
                    "matchingSkills": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "skillGaps": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "skill": {"type": "STRING"},
                                "reason": {"type": "STRING"}
                            }
                        }
                    },
                    "actionableSteps": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "skillGap": {"type": "STRING"},
                                "suggestion": {"type": "STRING"}
                            }
                        }
                    },
                    "overallVerdict": {"type": "STRING"}
                }
            }
        )
    )
    return json.loads(response.text)

class SuggestedStepsRequest(BaseModel):
    analysisResult: dict

@app.post("/api/suggested-steps")
async def suggested_steps(req: SuggestedStepsRequest):
    weaknessesText = ", ".join([w.get("point", "") for w in req.analysisResult.get("weaknesses", [])])
    prompt = f"""Based on this resume analysis summary: "{req.analysisResult.get('summary')}" and these weaknesses: "{weaknessesText}", suggest 2-3 immediate, actionable next steps for the user's career development. Frame these as direct recommendations. For each suggestion, also provide a 'targetTab' which is the most relevant section of the app to complete this action. The valid targetTab values are: 'analysis', 'jobs', 'trajectory', 'editor', 'linkedin', 'video', or 'vibe'."""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "steps": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "suggestion": {"type": "STRING"},
                                "targetTab": {"type": "STRING"}
                            }
                        }
                    }
                }
            }
        )
    )
    try:
        return json.loads(response.text)
    except:
        return {"steps": [{"suggestion": "Explore your suggested career paths in the Analysis Report.", "targetTab": "analysis"}]}

class LinkedInOptRequest(BaseModel):
    currentHeadline: str
    currentAbout: str
    targetIndustry: str

@app.post("/api/optimize-linkedin")
async def optimize_linkedin(req: LinkedInOptRequest):
    prompt = f"""You are an expert LinkedIn profile coach and copywriter. Rewrite the following LinkedIn headline and 'About' section to be more compelling and optimized for recruiters in the "{req.targetIndustry}" industry.
    Current Headline: "{req.currentHeadline}"
    Current About Section: "{req.currentAbout}"
    The rewritten versions should:
    - Use relevant keywords for the target industry.
    - Have a strong, professional, and engaging tone.
    - Clearly articulate the person's value proposition.
    - Include a subtle call to action in the 'About' section.
    - Provide a list of the key improvements you made."""

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "optimizedHeadline": {"type": "STRING"},
                    "optimizedAbout": {"type": "STRING"},
                    "keyImprovements": {"type": "ARRAY", "items": {"type": "STRING"}}
                }
            }
        )
    )
    return json.loads(response.text)

class VideoPitchRequest(BaseModel):
    frames: List[str]
    transcript: str

@app.post("/api/analyze-video-pitch")
async def analyze_video_pitch(req: VideoPitchRequest):
    prompt = f"""You are an expert communication coach. Analyze the following video pitch based on the provided sequence of image frames and the speech transcript. Provide constructive, actionable feedback.
    **Speech Transcript:**
    ---
    {req.transcript or '(No speech detected)'}
    ---
    **Analysis Instructions:**
    Based on the image frames, evaluate:
    - **Body Language:** Is the posture confident? Are there any distracting movements?
    - **Eye Contact:** Does the person appear to be looking at the camera/audience?
    - **Professionalism:** Is the background and attire appropriate?
    Based on the speech transcript, evaluate:
    - **Speech Clarity:** Is the language clear and easy to understand? Are there filler words?
    - **Pacing:** Is the speaking rate appropriate (not too fast or slow)?
    Provide a score from 0 to 100 for each category and brief feedback.
    Then, provide a concise overall feedback summary and a list of the top 3 actionable improvements."""

    import base64
    contents = []
    for frame in req.frames:
        contents.append(
            types.Part.from_bytes(
                data=base64.b64decode(frame.split(',')[1] if ',' in frame else frame),
                mime_type='image/jpeg'
            )
        )
    contents.append(types.Part.from_text(text=prompt))

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "speechClarity": {"type": "OBJECT", "properties": {"score": {"type": "INTEGER"}, "feedback": {"type": "STRING"}}},
                    "pacing": {"type": "OBJECT", "properties": {"score": {"type": "INTEGER"}, "feedback": {"type": "STRING"}}},
                    "bodyLanguage": {"type": "OBJECT", "properties": {"score": {"type": "INTEGER"}, "feedback": {"type": "STRING"}}},
                    "eyeContact": {"type": "OBJECT", "properties": {"score": {"type": "INTEGER"}, "feedback": {"type": "STRING"}}},
                    "professionalism": {"type": "OBJECT", "properties": {"score": {"type": "INTEGER"}, "feedback": {"type": "STRING"}}},
                    "overallFeedback": {"type": "STRING"},
                    "actionableImprovements": {"type": "ARRAY", "items": {"type": "STRING"}}
                }
            }
        )
    )
    return json.loads(response.text)

class CompanyVibeRequest(BaseModel):
    company: str
    userVibe: dict

@app.post("/api/company-vibe")
async def company_vibe(req: CompanyVibeRequest):
    prompt = f"""You are an expert in organizational culture and employer branding. Analyze the cultural 'vibe' of the company "{req.company}".
    Also, consider the following preferences of the candidate:
    - Pace: {req.userVibe.get('pace')}
    - Collaboration: {req.userVibe.get('collaboration')}
    - Structure: {req.userVibe.get('structure')}
    - Feedback: {req.userVibe.get('feedback')}

    Use your search tool to find recent news, employee reviews (like Glassdoor), or company culture blogs about {req.company}.

    Based on your findings, provide:
    1. A 'companyVibe' profile.
    2. A 'vibeFitScore' from 0-100 indicating how well the company matches the candidate's preferences.
    3. A brief 'vibeSummary' of the company's culture.
    4. 'matchReasoning' explaining why the score was given.
    """

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}],
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "vibeFitScore": {"type": "INTEGER"},
                    "vibeSummary": {"type": "STRING"},
                    "matchReasoning": {"type": "STRING"},
                    "companyVibe": {
                        "type": "OBJECT",
                        "properties": {
                            "pace": {"type": "STRING"},
                            "collaboration": {"type": "STRING"},
                            "structure": {"type": "STRING"},
                            "workLifeBalance": {"type": "STRING"},
                            "keywords": {"type": "ARRAY", "items": {"type": "STRING"}}
                        }
                    }
                }
            }
        )
    )
    try:
        text = response.text.strip()
        import re
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            return json.loads(json_match.group(0))
        return json.loads(text)
    except:
        return {}

# ---------------------------------------------------------------------------
# Multi-Agent System Endpoints (LangGraph + MCP)
# ---------------------------------------------------------------------------

class ProfileAnalysisRequest(BaseModel):
    githubUsername: Optional[str] = None
    linkedinInput: Optional[str] = None
    linkedinInputType: Optional[str] = "text"  # "url" or "text"
    resumeText: Optional[str] = None

@app.post("/api/agent/analyze-profiles")
async def agent_analyze_profiles(req: ProfileAnalysisRequest):
    """Run the full multi-agent career intelligence pipeline."""
    from agents.orchestrator import career_intelligence_graph
    
    initial_state = {
        "messages": [],
        "github_username": req.githubUsername,
        "linkedin_input": req.linkedinInput,
        "linkedin_input_type": req.linkedinInputType,
        "resume_text": req.resumeText,
        "github_profile": None,
        "github_repos": None,
        "github_contributions": None,
        "linkedin_profile": None,
        "combined_profile": None,
        "career_analysis": None,
        "resume_recommendations": None,
        "job_recommendations": None,
        "interview_prep": None,
        "next_agent": None,
        "completed_agents": [],
        "agent_logs": [],
        "final_report": None,
    }
    
    result = await career_intelligence_graph.ainvoke(initial_state)
    
    return {
        "combined_profile": result.get("combined_profile"),
        "career_analysis": result.get("career_analysis"),
        "resume_recommendations": result.get("resume_recommendations"),
        "job_recommendations": result.get("job_recommendations"),
        "interview_prep": result.get("interview_prep"),
        "final_report": result.get("final_report"),
        "agent_logs": result.get("agent_logs", []),
        "github_profile": result.get("github_profile"),
        "github_repos": result.get("github_repos"),
        "linkedin_profile": result.get("linkedin_profile"),
    }


class AnalyzeProfilesStreamRequest(BaseModel):
    githubUsername: Optional[str] = None
    linkedinInput: Optional[str] = None
    linkedinInputType: Optional[str] = "text"
    resumeText: Optional[str] = None

@app.post("/api/agent/analyze-profiles-stream")
async def agent_analyze_profiles_stream(req: AnalyzeProfilesStreamRequest):
    """
    SSE streaming endpoint for the multi-agent pipeline.
    Streams agent activity logs in real-time.
    """
    from agents.orchestrator import career_intelligence_graph
    
    # Sanitize GitHub input: extract username if a URL was provided
    githubUsername = req.githubUsername
    if githubUsername and githubUsername.startswith("http"):
        githubUsername = githubUsername.rstrip("/").split("/")[-1]
        
    # Sanitize LinkedIn input: auto-detect URL type
    linkedinInputType = req.linkedinInputType
    linkedinInput = req.linkedinInput
    if linkedinInput and linkedinInput.startswith("http"):
        linkedinInputType = "url"
    
    resumeText = req.resumeText
    
    initial_state = {
        "messages": [],
        "github_username": githubUsername,
        "linkedin_input": linkedinInput,
        "linkedin_input_type": linkedinInputType,
        "resume_text": resumeText,
        "github_profile": None,
        "github_repos": None,
        "github_contributions": None,
        "linkedin_profile": None,
        "combined_profile": None,
        "career_analysis": None,
        "resume_recommendations": None,
        "job_recommendations": None,
        "interview_prep": None,
        "next_agent": None,
        "completed_agents": [],
        "agent_logs": [],
        "final_report": None,
    }
    
    async def event_generator():
        last_log_index = 0
        final_state = {}
        
        async for event in career_intelligence_graph.astream(initial_state):
            # Extract the node name and its output
            for node_name, node_output in event.items():
                final_state.update(node_output)
                # Stream new log entries
                logs = node_output.get("agent_logs", [])
                for log in logs[last_log_index:]:
                    yield f"data: {json.dumps({'type': 'log', 'data': log})}\n\n"
                last_log_index = len(logs)
                
                # Stream completed agent data
                completed = node_output.get("completed_agents", [])
                if completed:
                    latest_agent = completed[-1] if completed else None
                    if latest_agent:
                        agent_data = {}
                        if latest_agent == "profile":
                            agent_data = {
                                "github_profile": node_output.get("github_profile"),
                                "github_repos": node_output.get("github_repos"),
                                "linkedin_profile": node_output.get("linkedin_profile"),
                                "combined_profile": node_output.get("combined_profile"),
                            }
                        elif latest_agent == "career":
                            agent_data = {"career_analysis": node_output.get("career_analysis")}
                        elif latest_agent == "resume":
                            agent_data = {"resume_recommendations": node_output.get("resume_recommendations")}
                        elif latest_agent == "jobs":
                            agent_data = {"job_recommendations": node_output.get("job_recommendations")}
                        elif latest_agent == "interview":
                            agent_data = {"interview_prep": node_output.get("interview_prep")}
                        
                        yield f"data: {json.dumps({'type': 'agent_complete', 'agent': latest_agent, 'data': agent_data})}\n\n"
                
                # Stream final report (now done at the end)
                pass
        
        yield f"data: {json.dumps({'type': 'final_report', 'data': final_state})}\n\n"
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


class GitHubProfileRequest(BaseModel):
    username: str

@app.post("/api/agent/github-profile")
async def agent_github_profile(req: GitHubProfileRequest):
    """Quick endpoint to fetch only GitHub profile data."""
    from agents.orchestrator import quick_profile_graph
    
    username = req.username
    if username and username.startswith("http"):
        username = username.rstrip("/").split("/")[-1]
    
    initial_state = {
        "messages": [],
        "github_username": username,
        "linkedin_input": None,
        "linkedin_input_type": None,
        "resume_text": None,
        "github_profile": None,
        "github_repos": None,
        "github_contributions": None,
        "combined_profile": None,
        "agent_logs": [],
    }
    
    result = await quick_profile_graph.ainvoke(initial_state)
    
    return {
        "github_profile": result.get("github_profile"),
        "github_repos": result.get("github_repos"),
        "github_contributions": result.get("github_contributions"),
        "combined_profile": result.get("combined_profile"),
        "agent_logs": result.get("agent_logs", []),
    }


class LinkedInProfileRequest(BaseModel):
    input: str
    inputType: str = "text"  # "url" or "text"

@app.post("/api/agent/linkedin-profile")
async def agent_linkedin_profile(req: LinkedInProfileRequest):
    """Quick endpoint to parse/fetch only LinkedIn profile data."""
    from agents.orchestrator import quick_profile_graph
    
    linkedin_input = req.input
    linkedin_type = req.inputType
    if linkedin_input and linkedin_input.startswith("http"):
        linkedin_type = "url"
    
    initial_state = {
        "messages": [],
        "github_username": None,
        "linkedin_input": linkedin_input,
        "linkedin_input_type": linkedin_type,
        "resume_text": None,
        "github_profile": None,
        "github_repos": None,
        "github_contributions": None,
        "linkedin_profile": None,
        "combined_profile": None,
        "career_analysis": None,
        "resume_recommendations": None,
        "job_recommendations": None,
        "interview_prep": None,
        "next_agent": None,
        "completed_agents": [],
        "agent_logs": [],
        "final_report": None,
    }
    
    result = await quick_profile_graph.ainvoke(initial_state)
    
    return {
        "linkedin_profile": result.get("linkedin_profile"),
        "combined_profile": result.get("combined_profile"),
        "agent_logs": result.get("agent_logs", []),
    }


from agents.job_agent import job_agent_node
from agents.github_oss_agent import github_oss_agent_node

class ChatJobSearchRequest(BaseModel):
    combined_profile: dict
    career_analysis: Optional[dict] = None

class ChatOSSSearchRequest(BaseModel):
    combined_profile: dict
    target_job: dict

@app.post("/api/chat/job-search")
async def chat_job_search(req: ChatJobSearchRequest):
    state = {
        "combined_profile": req.combined_profile,
        "career_analysis": req.career_analysis,
        "agent_logs": []
    }
    result = await job_agent_node(state)
    return {
        "job_recommendations": result.get("job_recommendations", []),
        "agent_logs": result.get("agent_logs", [])
    }

@app.post("/api/chat/oss-search")
async def chat_oss_search(req: ChatOSSSearchRequest):
    state = {
        "combined_profile": req.combined_profile,
        "target_job": req.target_job,
        "agent_logs": []
    }
    result = await github_oss_agent_node(state)
    return {
        "oss_recommendations": result.get("oss_recommendations", []),
        "agent_logs": result.get("agent_logs", [])
    }
from agents.dsa_agent import dsa_agent_node
from agents.system_design_agent import system_design_agent_node
from agents.core_subjects_agent import core_subjects_agent_node
from agents.roadmap_agent import roadmap_agent_node

class ChatCompanySearchRequest(BaseModel):
    combined_profile: dict
    target_company: str

@app.post("/api/chat/dsa-questions")
async def chat_dsa_questions(req: ChatCompanySearchRequest):
    state = {
        "combined_profile": req.combined_profile,
        "target_company": req.target_company,
        "agent_logs": []
    }
    result = await dsa_agent_node(state)
    return {
        "dsa_questions": result.get("dsa_questions", []),
        "agent_logs": result.get("agent_logs", [])
    }

@app.post("/api/chat/system-design-questions")
async def chat_system_design_questions(req: ChatCompanySearchRequest):
    state = {
        "combined_profile": req.combined_profile,
        "target_company": req.target_company,
        "agent_logs": []
    }
    result = await system_design_agent_node(state)
    return {
        "system_design_questions": result.get("system_design_questions", []),
        "agent_logs": result.get("agent_logs", [])
    }

@app.post("/api/chat/core-subjects-questions")
async def chat_core_subjects_questions(req: ChatCompanySearchRequest):
    state = {
        "combined_profile": req.combined_profile,
        "target_company": req.target_company,
        "agent_logs": []
    }
    result = await core_subjects_agent_node(state)
    return {
        "core_subjects_questions": result.get("core_subjects_questions", []),
        "agent_logs": result.get("agent_logs", [])
    }

@app.post("/api/chat/interview-roadmap")
async def chat_interview_roadmap(req: ChatCompanySearchRequest):
    state = {
        "combined_profile": req.combined_profile,
        "target_company": req.target_company,
        "agent_logs": []
    }
    result = await roadmap_agent_node(state)
    return {
        "interview_roadmap": result.get("interview_roadmap", []),
        "agent_logs": result.get("agent_logs", [])
    }

# Mount static files at the end
if os.path.isdir("dist"):
    app.mount("/", StaticFiles(directory="dist", html=True), name="static")
