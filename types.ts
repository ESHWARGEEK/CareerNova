
export interface StrengthWeakness {
  point: string;
  explanation: string;
}

export interface CareerPath {
  role: string;
  matchPercentage: number;
  reasoning: string;
  salaryRange: string;
  marketDemand: string;
  growthOutlook: string;
}

export interface AnalysisResult {
  summary: string;
  atsScore: number;
  strengths: StrengthWeakness[];
  weaknesses: StrengthWeakness[];
  suggestedRoles: CareerPath[];
  resume_text?: string;
}

export interface Suggestion {
  originalText: string;
  suggestedChange: string;
  explanation: string;
}

export interface ResumeSuggestionsResult {
  suggestions: Suggestion[];
}

export interface UpdatedAtsScoreResult {
    atsScore: number;
}

export interface RoadmapStep {
  stage: string;
  description: string;
  skillsToLearn: string[];
  projectIdeas: string[];
  resources: string[];
}

export interface RoadmapResult {
  roadmap: RoadmapStep[];
}

export interface InterviewTurn {
  speaker: 'user' | 'model';
  text: string;
}

export interface InterviewFeedback {
  clarityScore: number;
  clarityFeedback: string;
  relevanceScore: number;
  relevanceFeedback: string;
  confidenceScore: number;
  confidenceFeedback: string;
  overallFeedback: string;
  exampleImprovements: Array<{
    userAnswer: string;
    suggestion: string;
  }>;
  starMethodAdherence: {
    score: number;
    feedback: string;
  };
  relevantKeywordsUsed: string[];
  fillerWordCount: number;
  sentiment: 'Positive' | 'Neutral' | 'Negative';
}

export interface InterviewReportResult {
  feedback: InterviewFeedback;
}

export interface JobListing {
  title: string;
  company: string;
  location: string;
  description: string;
  url: string;
}

export interface GroundingChunk {
  web?: {
    uri: string;
    title: string;
  };
}

export type ApplicationStatus = 'Saved' | 'Applied' | 'Shortlisted' | 'Interviewing' | 'Offer Received' | 'Rejected';

export interface TrackedJob extends JobListing {
  id: string;
  status: ApplicationStatus;
  applicationDate?: string;
  notes?: string;
}

export interface AgentSearchHistoryItem {
  id: string;
  mission: string;
  date: string;
  resultCount: number;
}

export interface ExperienceEntry {
  company: string;
  role: string;
  dates: string;
  description: string[];
}

export interface EducationEntry {
  institution: string;
  degree: string;
  dates: string;
}

export interface ProjectEntry {
  name: string;
  description: string;
  technologies?: string;
  link?: string;
}

export interface StructuredResume {
  name: string;
  email: string;
  phone: string;
  linkedin?: string;
  location?: string;
  summary: string;
  experience: ExperienceEntry[];
  education: EducationEntry[];
  skills: string[];
  projects?: ProjectEntry[];
  certifications?: string[];
  languages?: string[];
}

export type MessageGoal = 'Informational Interview' | 'Referral Request' | 'General Networking';

export interface LinkedInConnection {
  name: string;
  title: string;
  linkedinUrl: string;
}

export interface LinkedInConnectionsResult {
  connections: LinkedInConnection[];
}

export interface TrajectoryStep {
  role: string;
  duration: string;
  keyResponsibilities: string[];
  skillsToAcquire: string[];
  suggestedResources: Array<{ name: string; url: string; }>;
}

export interface CareerTrajectoryResult {
  trajectory: TrajectoryStep[];
}

export interface SkillGap {
  skill: string;
  reason: string;
}

export interface ActionStep {
  skillGap: string;
  suggestion: string;
}

export interface JobFitAnalysisResult {
  fitScore: number;
  matchingSkills: string[];
  skillGaps: SkillGap[];
  actionableSteps: ActionStep[];
  overallVerdict: string;
}

export interface SuggestedNextStep {
  suggestion: string;
  targetTab: 'analysis' | 'jobs' | 'trajectory' | 'editor' | 'linkedin' | 'video' | 'vibe';
}

export interface LinkedInOptimizationResult {
  optimizedHeadline: string;
  optimizedAbout: string;
  keyImprovements: string[];
}

export interface VideoPitchFeedback {
  speechClarity: { score: number; feedback: string; };
  pacing: { score: number; feedback: string; };
  bodyLanguage: { score: number; feedback: string; };
  eyeContact: { score: number; feedback: string; };
  professionalism: { score: number; feedback: string; };
  overallFeedback: string;
  actionableImprovements: string[];
}

export interface UserVibeProfile {
  pace: 'Fast-paced & Dynamic' | 'Steady & Predictable';
  collaboration: 'Highly Collaborative' | 'Independent & Focused';
  structure: 'Structured & Hierarchical' | 'Flat & Autonomous';
  feedback: 'Direct & Frequent' | 'Indirect & Formal';
}

export interface CompanyVibe {
  pace: string;
  collaboration: string;
  structure: string;
  workLifeBalance: string;
  keywords: string[];
}

export interface CompanyVibeAnalysisResult {
  vibeFitScore: number;
  vibeSummary: string;
  matchReasoning: string;
  companyVibe: CompanyVibe;
}

// ---- Multi-Agent System Types ----

export interface GitHubProfile {
  username: string;
  name: string | null;
  bio: string | null;
  company: string | null;
  location: string | null;
  blog: string | null;
  followers: number;
  following: number;
  public_repos: number;
  created_at: string;
  avatar_url: string;
  html_url: string;
  hireable: boolean | null;
}

export interface GitHubRepo {
  name: string;
  description: string | null;
  language: string | null;
  stars: number;
  forks: number;
  topics: string[];
  updated_at: string;
  html_url: string;
}

export interface LinkedInProfileData {
  name?: string;
  headline?: string;
  location?: string;
  about?: string;
  description?: string;
  experience?: Array<{ title: string; details: string[] }>;
  education?: Array<{ institution: string; details: string[] }>;
  skills?: string[];
  source?: string;
  url?: string;
  error?: string;
  raw_text?: string;
}

export interface CombinedProfile {
  name?: string;
  headline?: string;
  location?: string;
  primary_skills?: string[];
  experience_level?: string;
  github_highlights?: string;
  linkedin_highlights?: string;
  tech_stack?: Record<string, string[]>;
  notable_projects?: Array<{ name: string; description: string }>;
  strengths?: string[];
  areas_to_develop?: string[];
  career_focus?: string;
  profile_completeness_score?: number;
  raw_analysis?: string;
}

export interface AgentActivityEvent {
  agent: string;
  action: string;
}

export interface CareerPath3 {
  role: string;
  fit_score: number;
  salary_range: string;
  market_demand: string;
  skills_needed: string[];
  timeline: string;
  action_items: string[];
}

export interface CareerAnalysisResult {
  current_level?: string;
  career_paths?: CareerPath3[];
  skills_assessment?: Record<string, number>;
  top_strengths?: string[];
  critical_gaps?: string[];
  learning_path?: Array<{ skill: string; resource: string; priority: string; estimated_time: string }>;
  market_competitiveness?: number;
  raw_analysis?: string;
}

export interface ResumeRecommendations {
  overall_score?: number;
  missing_github_projects?: Array<{ project_name: string; why_include: string; suggested_bullet: string }>;
  linkedin_enhancements?: string[];
  keyword_suggestions?: string[];
  section_rewrites?: Array<{ section: string; current: string; suggested: string; reason: string }>;
  ats_tips?: string[];
  priority_actions?: string[];
  raw_analysis?: string;
}

export interface JobRecommendation {
  title: string;
  company_type: string;
  fit_score: number;
  why_good_fit: string;
  key_matching_skills: string[];
  skills_to_highlight: string[];
  potential_concerns: string[];
  application_strategy: string;
  salary_estimate: string;
  search_keywords: string[];
}

export interface InterviewPrepData {
  technical_questions?: Array<{
    question: string;
    based_on: string;
    difficulty: string;
    model_answer_outline: string;
    follow_up: string;
  }>;
  behavioral_questions?: Array<{
    question: string;
    based_on: string;
    key_points: string[];
    star_framework: Record<string, string>;
  }>;
  system_design_questions?: Array<{
    question: string;
    why_relevant: string;
    key_concepts: string[];
    approach_outline: string;
  }>;
  preparation_tips?: string[];
  weak_areas?: string[];
  raw_analysis?: string;
}

export interface FinalReport {
  executive_summary?: string;
  top_3_actions?: string[];
  profile_strength?: number;
  career_readiness?: number;
  key_insights?: string[];
  quick_wins?: string[];
}

export interface ProfileIntelligenceResult {
  combined_profile: CombinedProfile | null;
  career_analysis: CareerAnalysisResult | null;
  resume_recommendations: ResumeRecommendations | null;
  job_recommendations: JobRecommendation[];
  interview_prep: InterviewPrepData | null;
  final_report: FinalReport | null;
  agent_logs: AgentActivityEvent[];
  github_profile: GitHubProfile | null;
  github_repos: GitHubRepo[];
  linkedin_profile: LinkedInProfileData | null;
}

