# CareerNova - Project Documentation

## 1. Core Features of the Application
CareerNova is a comprehensive, AI-driven career and job search assistant designed to help users navigate their professional journeys. The core features include:

*   **AI-Powered Resume Analysis & ATS Scoring:** Evaluates user resumes against industry standards, calculates an Applicant Tracking System (ATS) score, and provides actionable feedback for improvement.
*   **Job Fit Analysis:** Compares a user's resume and profile against specific job descriptions to determine compatibility and highlight skill gaps.
*   **Mock Interviews & Video Pitch Coaching:** Provides interactive, AI-driven interview practice (both text and video-based) tailored to the user's target roles.
*   **Intelligent Job Tracking:** Helps users organize their job applications, track statuses, and prepare tailored messages for recruiters.
*   **Automated Career Roadmaps:** Generates personalized learning paths and roadmaps based on the user's current skills and desired career goals.
*   **Multi-Agent AI Orchestration:** Utilizes specialized AI agents (Resume Agent, Interview Agent, Job Agent, Profile Agent) that work collaboratively to provide holistic career advice.

## 2. Core Components of the Application

### Frontend (Client-Side)
The frontend is built as a Single Page Application (SPA) providing an interactive user experience.
*   **Dashboard & Results Display:** The central hub (`DashboardPage.tsx`, `ResultsDisplay.tsx`) where users view their career metrics.
*   **Interactive Modals:** Specialized UI components for specific tasks, such as `AtsScoreModal.tsx`, `JobFitAnalysisModal.tsx`, `InterviewModal.tsx`, and `RoadmapModal.tsx`.
*   **AI Chat & Coaching:** Real-time interactive components like `ChatAnalyzer.tsx` and `VideoPitchCoachPage.tsx`.
*   **File Processing:** Components like `FileUpload.tsx` for uploading resumes (PDF/Word).

### Backend (Server-Side)
The backend acts as the AI engine and API gateway.
*   **LangGraph Orchestrator (`orchestrator.py`):** The brain of the application that routes user requests to the appropriate AI agents and manages the state of the conversation.
*   **Specialized AI Agents:**
    *   `resume_agent.py`: Parses and evaluates documents.
    *   `profile_agent.py`: Analyzes professional profiles (e.g., LinkedIn, GitHub).
    *   `job_agent.py`: Handles job matching and application tracking.
    *   `interview_agent.py`: Generates interview questions and evaluates user responses.
    *   `career_agent.py`: Creates learning paths and career roadmaps.
*   **API Layer (`main.py`):** Built with FastAPI to expose REST and WebSocket endpoints for the frontend to communicate with the AI agents.

---

## 3. Technology Stack & Learning Resources
If you want to rebuild or contribute to this project, you need to learn a Full-Stack architecture focused on AI integration.

### Frontend Technologies
1.  **React (v19) & Hooks:** The core UI library.
    *   *Resource:* [Official React Documentation](https://react.dev/learn)
2.  **TypeScript:** For type-safe JavaScript.
    *   *Resource:* [TypeScript Handbook](https://www.typescriptlang.org/docs/)
3.  **Vite:** The build tool and development server.
    *   *Resource:* [Vite Guide](https://vitejs.dev/guide/)
4.  **Tailwind CSS (or similar styling):** For responsive design.

### Backend Technologies
1.  **Python (3.10+):** The primary server language.
    *   *Resource:* [Automate the Boring Stuff with Python](https://automatetheboringstuff.com/)
2.  **FastAPI:** High-performance web framework for APIs.
    *   *Resource:* [FastAPI Official Tutorial](https://fastapi.tiangolo.com/tutorial/)
3.  **Uvicorn:** ASGI web server implementation for Python.

### AI & Data Engineering
1.  **Google GenAI (Gemini):** The core Large Language Model (LLM).
    *   *Resource:* [Google AI Studio Documentation](https://aistudio.google.com/app/prompts)
2.  **LangChain & LangGraph:** Frameworks for developing applications powered by LLMs and creating stateful multi-actor agents.
    *   *Resource:* [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
3.  **Model Context Protocol (MCP):** For providing context and external tools to the LLM.

---

## 4. Top 100 Interview Questions to Prepare For

If you are applying for a Full-Stack AI Developer role related to a stack like this, here are the top 100 questions you might encounter across various domains:

### React & Frontend (1-25)
1. What is the Virtual DOM and how does React use it?
2. Explain the React component lifecycle (or how `useEffect` mimics it).
3. What are React Hooks? Explain `useState` and `useEffect`.
4. How does Context API differ from Redux for state management?
5. What is prop drilling and how do you avoid it?
6. Explain the difference between Controlled and Uncontrolled components.
7. What are Higher-Order Components (HOCs)?
8. How does `React.memo` work and when should you use it?
9. Explain `useMemo` vs `useCallback`.
10. What is Server-Side Rendering (SSR) vs Client-Side Rendering (CSR)?
11. How do you handle routing in a React Single Page Application?
12. What are the benefits of using TypeScript with React?
13. Explain generic types in TypeScript.
14. What is the difference between an `interface` and a `type` in TypeScript?
15. How do you handle asynchronous operations in React components?
16. What are Error Boundaries in React?
17. Explain the concept of "lifting state up".
18. How does Vite differ from Webpack?
19. What are React Server Components (RSC)?
20. How do you optimize the performance of a React application?
21. What is the Shadow DOM?
22. Explain CSS-in-JS vs utility-first CSS (like Tailwind).
23. How do you test React components? (Jest, React Testing Library)
24. What are synthetic events in React?
25. Explain the concept of Hydration in web development.

### Python & FastAPI (26-50)
26. What is the Global Interpreter Lock (GIL) in Python?
27. Explain the difference between a list and a tuple in Python.
28. What are Python decorators and how do you write one?
29. How does memory management work in Python?
30. Explain `*args` and `**kwargs`.
31. What are generators and how do they differ from regular functions?
32. What is the difference between synchronous and asynchronous programming in Python?
33. How does the `asyncio` module work?
34. What is FastAPI and why is it considered fast?
35. How does FastAPI utilize Pydantic?
36. What is Dependency Injection in FastAPI?
37. Explain the difference between WSGI and ASGI.
38. How do you handle background tasks in FastAPI?
39. What is CORS and how do you configure it in FastAPI?
40. How do you write unit tests for a FastAPI application?
41. Explain the difference between `__init__` and `__new__` in Python.
42. What are metaclasses in Python?
43. How does Python handle multithreading vs multiprocessing?
44. What are Python context managers (`with` statement)?
45. Explain list comprehensions and dictionary comprehensions.
46. How do you handle exceptions in Python?
47. What is the difference between `@classmethod` and `@staticmethod`?
48. How do you handle file uploads in FastAPI?
49. What is WebSockets and how does FastAPI support it?
50. Explain middleware in the context of FastAPI.

### AI, LangChain, & LLMs (51-75)
51. What is a Large Language Model (LLM)?
52. Explain the concept of Prompt Engineering.
53. What is Few-Shot Prompting vs Zero-Shot Prompting?
54. What is Retrieval-Augmented Generation (RAG)?
55. How do vector databases work and why are they used with LLMs?
56. What is LangChain and what problem does it solve?
57. Explain the difference between a LangChain "Chain" and an "Agent".
58. What is LangGraph and how does it differ from traditional LangChain?
59. How do you manage conversational memory in LLM applications?
60. What are embeddings?
61. Explain tokenization in the context of LLMs.
62. How do you handle LLM hallucinations?
63. What is the Model Context Protocol (MCP)?
64. How do you structure a multi-agent system?
65. What is the difference between fine-tuning a model and using RAG?
66. How do you evaluate the output quality of an LLM?
67. What are temperature and Top-P settings in LLM generation?
68. Explain the concept of Semantic Search.
69. How do you handle rate limits and timeouts when calling LLM APIs?
70. What is a system prompt vs a user prompt?
71. How do you prevent prompt injection attacks?
72. What are the ethical considerations when building AI applications?
73. Explain how function calling / tool usage works with modern LLMs.
74. What is context window limit and how do you work around it?
75. How does LangGraph handle state management across agent nodes?

### System Design & Web Architecture (76-100)
76. What happens when you type a URL into a browser and press enter?
77. Explain the differences between REST and GraphQL.
78. What are HTTP methods and what do they signify (GET, POST, PUT, PATCH, DELETE)?
79. What is the difference between authentication and authorization?
80. Explain JWT (JSON Web Tokens) and how they work.
81. What is OAuth 2.0?
82. How do you design a scalable web application?
83. What is load balancing and what algorithms are commonly used?
84. Explain the difference between relational (SQL) and non-relational (NoSQL) databases.
85. When would you choose PostgreSQL over MongoDB?
86. What is database normalization?
87. Explain ACID properties in databases.
88. What is a CDN and why is it useful?
89. How do you design a caching strategy? (Redis, Memcached)
90. Explain the CAP theorem.
91. What is microservices architecture vs a monolithic architecture?
92. How do you handle state in a distributed system?
93. What is CI/CD and what tools do you use for it?
94. Explain Docker and containerization.
95. What is Kubernetes and when do you need it?
96. How do you monitor and log a production application?
97. Explain rate limiting and how you would implement it.
98. What is WebRTC and how does it differ from WebSockets?
99. How do you handle database migrations?
100. Design an architecture for a real-time AI chat application.
