import { GoogleGenAI, Type } from "@google/genai";
import { AnalysisResult, CareerPath, InterviewTurn, RoadmapResult, ResumeSuggestionsResult, UpdatedAtsScoreResult, JobListing, StructuredResume, LinkedInConnectionsResult, CareerTrajectoryResult, JobFitAnalysisResult, MessageGoal, LinkedInConnection, SuggestedNextStep, LinkedInOptimizationResult, VideoPitchFeedback, InterviewReportResult, UserVibeProfile, CompanyVibeAnalysisResult, ProfileIntelligenceResult } from "../types";

// The GoogleGenAI client is only needed now for the Live API WebSockets
export const ai = new GoogleGenAI({
    apiKey: "proxy-key",
    httpOptions: {
        baseUrl: window.location.origin + "/api/gemini"
    }
});

// We keep this function signature for backward compatibility if any component uses it,
// but the backend now handles file extraction in analyzeResume.
export const getTextFromFile = async (file: File): Promise<string> => {
    // Basic text extraction for components that might still call this directly
    if (file.type === 'text/plain') {
        return await file.text();
    }
    throw new Error("getTextFromFile is deprecated. The backend now handles PDF/DOCX extraction directly.");
};

export const analyzeResume = async (file: File): Promise<AnalysisResult> => {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch('/api/analyze-resume', {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Failed to analyze resume: ${errorText}`);
    }

    return response.json();
};

export const getCareerRoadmap = async (careerPath: CareerPath, resumeSummary: string): Promise<RoadmapResult> => {
    const response = await fetch('/api/career-roadmap', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ careerPath, resumeSummary }),
    });
    if (!response.ok) throw new Error("Failed to get career roadmap");
    return response.json();
}

export const getResumeSuggestions = async (resumeText: string): Promise<ResumeSuggestionsResult> => {
    const response = await fetch('/api/resume-suggestions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resumeText }),
    });
    if (!response.ok) throw new Error("Failed to get resume suggestions");
    return response.json();
}

export const getUpdatedAtsScore = async (resumeText: string): Promise<UpdatedAtsScoreResult> => {
    const response = await fetch('/api/ats-score', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resumeText }),
    });
    if (!response.ok) throw new Error("Failed to get ATS score");
    return response.json();
}

export const findJobListings = async (role: string, location: string, resumeSummary: string): Promise<{ listings: JobListing[], groundingMetadata: any }> => {
    const response = await fetch('/api/job-listings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ role, location, resumeSummary }),
    });
    if (!response.ok) throw new Error("Failed to find job listings");
    const data = await response.json();
    return { listings: data.listings, groundingMetadata: null };
};

export const runJobSearchAgentStream = async function* (mission: string, resumeSummary: string) {
    const url = new URL('/api/job-search-agent', window.location.origin);
    url.searchParams.append('mission', mission);
    url.searchParams.append('resumeSummary', resumeSummary);

    const response = await fetch(url.toString());
    const reader = response.body?.getReader();
    const decoder = new TextDecoder();

    if (!reader) throw new Error("Could not start stream");

    let buffer = '';
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const dataStr = line.replace('data: ', '');
                if (dataStr === '[DONE]') return;
                try {
                    const data = JSON.parse(dataStr);
                    yield { text: data.text };
                } catch (e) {
                    console.error("Failed to parse SSE data", e);
                }
            }
        }
    }
};

export const getInterviewFeedback = async (transcript: InterviewTurn[]): Promise<InterviewReportResult> => {
    const response = await fetch('/api/interview-feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript }),
    });
    if (!response.ok) throw new Error("Failed to get interview feedback");
    return response.json();
};

export const structureResumeForPdf = async (resumeText: string): Promise<StructuredResume> => {
    const response = await fetch('/api/structure-resume', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resumeText }),
    });
    if (!response.ok) throw new Error("Failed to structure resume");
    return response.json();
};

export const findLinkedInConnections = async (company: string, role: string): Promise<LinkedInConnectionsResult> => {
    const response = await fetch('/api/linkedin-connections', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ company, role }),
    });
    if (!response.ok) throw new Error("Failed to find LinkedIn connections");
    return response.json();
};

export const craftNetworkingMessage = async (
    connection: Pick<LinkedInConnection, 'name' | 'title'> & { company: string },
    goal: MessageGoal,
    resumeSummary: string,
    jobDetails?: string
): Promise<string> => {
    const response = await fetch('/api/craft-networking-message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ connection, goal, resumeSummary, jobDetails }),
    });
    if (!response.ok) throw new Error("Failed to craft message");
    const data = await response.json();
    return data.message;
};

export const getCareerTrajectory = async (dreamJob: string, resumeSummary: string): Promise<CareerTrajectoryResult> => {
    const response = await fetch('/api/career-trajectory', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dreamJob, resumeSummary }),
    });
    if (!response.ok) throw new Error("Failed to get career trajectory");
    return response.json();
};

export const getJobFitAnalysis = async (resumeText: string, jobDescription: string): Promise<JobFitAnalysisResult> => {
    const response = await fetch('/api/job-fit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resumeText, jobDescription }),
    });
    if (!response.ok) throw new Error("Failed to get job fit analysis");
    return response.json();
};

export const getSuggestedNextSteps = async (analysisResult: AnalysisResult): Promise<{steps: SuggestedNextStep[]}> => {
    const response = await fetch('/api/suggested-steps', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analysisResult }),
    });
    if (!response.ok) throw new Error("Failed to get suggested next steps");
    return response.json();
};

export const optimizeLinkedInProfile = async (
    currentHeadline: string,
    currentAbout: string,
    targetIndustry: string
): Promise<LinkedInOptimizationResult> => {
    const response = await fetch('/api/optimize-linkedin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ currentHeadline, currentAbout, targetIndustry }),
    });
    if (!response.ok) throw new Error("Failed to optimize LinkedIn profile");
    return response.json();
};

export const analyzeVideoPitch = async (frames: string[], transcript: string): Promise<VideoPitchFeedback> => {
    const response = await fetch('/api/analyze-video-pitch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ frames, transcript }),
    });
    if (!response.ok) throw new Error("Failed to analyze video pitch");
    return response.json();
};

export const getCompanyVibeAnalysis = async (company: string, userVibe: UserVibeProfile): Promise<CompanyVibeAnalysisResult> => {
    const response = await fetch('/api/company-vibe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ company, userVibe }),
    });
    if (!response.ok) throw new Error("Failed to get company vibe analysis");
    return response.json();
};

// ---- Multi-Agent System Services ----

export const analyzeProfiles = async (
    githubUsername?: string,
    linkedinInput?: string,
    linkedinInputType?: string,
    resumeText?: string
): Promise<ProfileIntelligenceResult> => {
    const response = await fetch('/api/agent/analyze-profiles', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ githubUsername, linkedinInput, linkedinInputType, resumeText }),
    });
    if (!response.ok) throw new Error("Failed to analyze profiles");
    return response.json();
};

export const analyzeProfilesStream = async function* (
    githubUsername?: string,
    linkedinInput?: string,
    linkedinInputType?: string,
    resumeText?: string
) {
    const response = await fetch('/api/agent/analyze-profiles-stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ githubUsername, linkedinInput, linkedinInputType, resumeText })
    });
    const reader = response.body?.getReader();
    const decoder = new TextDecoder();

    if (!reader) throw new Error("Could not start stream");

    let buffer = '';
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const dataStr = line.replace('data: ', '');
                if (dataStr === '[DONE]') return;
                try {
                    yield JSON.parse(dataStr);
                } catch (e) {
                    console.error("Failed to parse SSE data", e);
                }
            }
        }
    }
};

export const fetchGitHubProfileAgent = async (username: string) => {
    const response = await fetch('/api/agent/github-profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username }),
    });
    if (!response.ok) throw new Error("Failed to fetch GitHub profile");
    return response.json();
};

export const parseLinkedInProfileAgent = async (input: string, inputType: string = "text") => {
    const response = await fetch('/api/agent/linkedin-profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ input, inputType }),
    });
    if (!response.ok) throw new Error("Failed to parse LinkedIn profile");
    return response.json();
};

export const chatJobSearch = async (state: any): Promise<{job_recommendations: any[], agent_logs: any[]}> => {
    const combined_profile = state.combined_profile || state;
    const career_analysis = state.career_analysis || {};
    const response = await fetch('/api/chat/job-search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ combined_profile: combined_profile, career_analysis: career_analysis }),
    });
    if (!response.ok) throw new Error("Failed to search jobs");
    return response.json();
};

export const chatOSSSearch = async (combinedProfile: any, targetJob: any): Promise<{oss_recommendations: any[], agent_logs: any[]}> => {
    const cp = combinedProfile.combined_profile || combinedProfile;
    const response = await fetch('/api/chat/oss-search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ combined_profile: cp, target_job: targetJob }),
    });
    if (!response.ok) throw new Error("Failed to search open source projects");
    return response.json();
};

export const chatDSAQuestions = async (combinedProfile: any, targetCompany: string): Promise<{dsa_questions: any[], agent_logs: any[]}> => {
    const cp = combinedProfile.combined_profile || combinedProfile;
    const response = await fetch('/api/chat/dsa-questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ combined_profile: cp, target_company: targetCompany }),
    });
    if (!response.ok) throw new Error("Failed to get DSA questions");
    return response.json();
};

export const chatSystemDesignQuestions = async (combinedProfile: any, targetCompany: string): Promise<{system_design_questions: any[], agent_logs: any[]}> => {
    const cp = combinedProfile.combined_profile || combinedProfile;
    const response = await fetch('/api/chat/system-design-questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ combined_profile: cp, target_company: targetCompany }),
    });
    if (!response.ok) throw new Error("Failed to get System Design questions");
    return response.json();
};

export const chatCoreSubjectsQuestions = async (combinedProfile: any, targetCompany: string): Promise<{core_subjects_questions: any[], agent_logs: any[]}> => {
    const cp = combinedProfile.combined_profile || combinedProfile;
    const response = await fetch('/api/chat/core-subjects-questions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ combined_profile: cp, target_company: targetCompany }),
    });
    if (!response.ok) throw new Error("Failed to get Core Subjects questions");
    return response.json();
};

export const chatInterviewRoadmap = async (combinedProfile: any, targetCompany: string): Promise<{interview_roadmap: any[], agent_logs: any[]}> => {
    const cp = combinedProfile.combined_profile || combinedProfile;
    const response = await fetch('/api/chat/interview-roadmap', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ combined_profile: cp, target_company: targetCompany }),
    });
    if (!response.ok) throw new Error("Failed to get interview roadmap");
    return response.json();
};
