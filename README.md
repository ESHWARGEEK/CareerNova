# CareerNova 🚀

CareerNova is a comprehensive, AI-driven career and job search assistant designed to help users navigate their professional journeys. It leverages a multi-agent AI orchestration system to provide holistic career advice.

## ✨ Core Features

*   **AI-Powered Resume Analysis & ATS Scoring:** Evaluates user resumes against industry standards, calculates an Applicant Tracking System (ATS) score, and provides actionable feedback for improvement.
*   **Job Fit Analysis:** Compares a user's resume and profile against specific job descriptions to determine compatibility and highlight skill gaps.
*   **Mock Interviews & Video Pitch Coaching:** Provides interactive, AI-driven interview practice (both text and video-based) tailored to the user's target roles.
*   **Intelligent Job Tracking:** Helps users organize their job applications, track statuses, and prepare tailored messages for recruiters.
*   **Automated Career Roadmaps:** Generates personalized learning paths and roadmaps based on the user's current skills and desired career goals.

## ⚙️ How It Works (Architecture)

### Frontend (Client-Side)
The frontend is built as a Single Page Application (SPA) providing an interactive user experience using **React (v19)**, **Vite**, and **Tailwind CSS**.
It features a Dashboard, Interactive Modals for ATS Scoring and Job Fit Analysis, AI Chat & Coaching interfaces, and File Processing for resume uploads.

### Backend (Server-Side)
The backend acts as the AI engine and API gateway, built with **Python**, **FastAPI**, and **Uvicorn**.
*   **LangGraph Orchestrator:** Routes user requests to appropriate AI agents and manages conversation state.
*   **Specialized AI Agents:** Dedicated agents for Resumes, Profiles, Jobs, Interviews, and Career Roadmapping.
*   **AI Integration:** Powered by Google GenAI (Gemini) and the Model Context Protocol (MCP).

## 🚀 Setup and Installation

### Prerequisites
*   Node.js and npm
*   Python 3.10+
*   Google Gemini API Key

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ESHWARGEEK/CareerNova.git
   cd CareerNova
   ```

2. **Backend Setup:**
   ```bash
   python -m venv venv
   # On Windows: venv\Scripts\activate
   # On macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Frontend Setup:**
   ```bash
   npm install
   ```

4. **Environment Variables:**
   Create a `.env` file in the root directory and add your API keys:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

### Running the Application

*   **Development Mode (Frontend & Backend):**
    ```bash
    # Start the FastAPI backend
    npm run dev:backend
    
    # In a new terminal, start the Vite frontend
    npm run dev
    ```
    The application will be available at `http://localhost:5173`.

*   **Production Build:**
    ```bash
    npm run build
    npm run start
    ```

## 📚 Technical Stack

*   **Frontend:** React, TypeScript, Vite, Tailwind CSS
*   **Backend:** Python, FastAPI, Uvicorn
*   **AI Frameworks:** LangChain, LangGraph, Google GenAI (Gemini), MCP
