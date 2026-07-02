import React, { useState, useRef, useEffect } from 'react';
import { Card } from './Card';
import { TrackedJob, ApplicationStatus } from '../types';
import { BotMessageSquareIcon, SendIcon, GithubIcon, LinkedinIcon, BriefcaseIcon, SparklesIcon, ExternalLinkIcon, CodeIcon, ServerIcon, BookOpenIcon, MapIcon } from './IconComponents';
import { analyzeProfilesStream, chatJobSearch, chatOSSSearch, chatDSAQuestions, chatSystemDesignQuestions, chatCoreSubjectsQuestions, chatInterviewRoadmap } from '../services/geminiService';

const TRACKED_JOBS_KEY = 'trackedJobs';

interface ChatMessage {
    id: string;
    role: 'bot' | 'user';
    type: 'text' | 'job_list' | 'oss_list' | 'loader' | 'dsa_list' | 'sysdesign_list' | 'core_subjects_list' | 'roadmap_view';
    text?: string;
    jobs?: any[];
    oss_projects?: any[];
    dsa_questions?: any[];
    sysdesign_questions?: any[];
    core_questions?: any[];
    roadmap?: any[];
    isStreaming?: boolean;
}

// --- Job Tracking helpers ---
function loadTrackedJobs(): TrackedJob[] {
    try {
        const data = localStorage.getItem(TRACKED_JOBS_KEY);
        return data ? JSON.parse(data) : [];
    } catch { return []; }
}

function saveTrackedJobs(jobs: TrackedJob[]) {
    localStorage.setItem(TRACKED_JOBS_KEY, JSON.stringify(jobs));
}

function isJobTracked(title: string, company: string): boolean {
    const jobs = loadTrackedJobs();
    return jobs.some(j => j.title === title && j.company === company);
}

function trackJob(job: any, status: ApplicationStatus = 'Saved'): boolean {
    const jobs = loadTrackedJobs();
    if (jobs.some(j => j.title === job.title && j.company === (job.company_type || job.company))) {
        return false; // already tracked
    }
    const newJob: TrackedJob = {
        id: Date.now().toString() + Math.random().toString(36).slice(2),
        title: job.title || 'Unknown Title',
        company: job.company_type || job.company || 'Unknown Company',
        location: job.location || 'Remote',
        description: job.reason_for_fit || job.description || '',
        url: job.search_keywords || job.url || '',
        status,
        applicationDate: new Date().toISOString().split('T')[0],
    };
    jobs.push(newJob);
    saveTrackedJobs(jobs);
    return true;
}

// --- Job Card Sub-Component ---
const JobCard: React.FC<{
    job: any;
    idx: number;
    onFindProjects: (job: any) => void;
    onTrackStatusChange: () => void;
}> = ({ job, idx, onFindProjects, onTrackStatusChange }) => {
    const [tracked, setTracked] = useState(isJobTracked(job.title, job.company_type || job.company));
    const [selectedStatus, setSelectedStatus] = useState<ApplicationStatus>('Saved');

    const applyUrl = job.search_keywords || job.url || '';
    const hasLink = applyUrl && (applyUrl.startsWith('http://') || applyUrl.startsWith('https://'));

    const handleTrack = () => {
        const success = trackJob(job, selectedStatus);
        if (success) {
            setTracked(true);
            onTrackStatusChange();
        }
    };

    return (
        <div className="bg-black/40 rounded-xl p-4 border border-purple-500/20 hover:border-purple-500/40 transition-all">
            {/* Header */}
            <div className="flex justify-between items-start mb-2">
                <h3 className="font-bold text-lg text-white">{job.title || 'Untitled Position'}</h3>
                {job.match_percentage && (
                    <span className="bg-green-500/20 text-green-400 text-xs font-bold px-2 py-1 rounded flex-shrink-0 ml-2">
                        {job.match_percentage}% Match
                    </span>
                )}
            </div>

            {/* Company & Location */}
            <div className="flex flex-wrap gap-2 mb-3">
                <span className="text-sm font-semibold text-gray-300">{job.company_type || job.company || 'Unknown Company'}</span>
                {job.location && (
                    <span className="text-sm text-gray-500">📍 {job.location}</span>
                )}
            </div>

            {/* Fit Reason */}
            {(job.reason_for_fit || job.description) && (
                <div className="bg-purple-500/10 rounded-lg p-3 mb-4">
                    <p className="text-xs font-semibold text-purple-300 mb-1 flex items-center gap-1">
                        <SparklesIcon className="w-3 h-3" /> Why this fits you:
                    </p>
                    <p className="text-sm text-purple-100/80 leading-relaxed">
                        {(job.reason_for_fit || job.description || '').slice(0, 300)}
                        {(job.reason_for_fit || job.description || '').length > 300 ? '...' : ''}
                    </p>
                </div>
            )}

            {/* Actions Row */}
            <div className="flex flex-wrap gap-2 mt-3 pt-3 border-t border-white/5">
                {/* Apply Link */}
                {hasLink ? (
                    <a
                        href={applyUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs flex items-center gap-1 bg-indigo-500/20 text-indigo-300 hover:bg-indigo-500/40 py-2 px-4 rounded font-bold transition-colors"
                    >
                        <ExternalLinkIcon className="w-3.5 h-3.5" /> Apply Now
                    </a>
                ) : (
                    <a
                        href={`https://www.google.com/search?q=${encodeURIComponent((job.title || '') + ' ' + (job.company_type || job.company || '') + ' job apply')}`}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs flex items-center gap-1 bg-indigo-500/20 text-indigo-300 hover:bg-indigo-500/40 py-2 px-4 rounded font-bold transition-colors"
                    >
                        <ExternalLinkIcon className="w-3.5 h-3.5" /> Search Job
                    </a>
                )}

                {/* Find Projects */}
                <button
                    onClick={() => onFindProjects(job)}
                    className="text-xs flex items-center gap-1 bg-gray-700 text-white hover:bg-gray-600 py-2 px-4 rounded font-bold transition-colors"
                >
                    <GithubIcon className="w-4 h-4" /> Find Projects
                </button>

                {/* Track Job */}
                {tracked ? (
                    <span className="text-xs flex items-center gap-1 bg-green-500/20 text-green-400 py-2 px-4 rounded font-bold">
                        ✓ Tracked
                    </span>
                ) : (
                    <div className="flex items-center gap-1">
                        <select
                            value={selectedStatus}
                            onChange={(e) => setSelectedStatus(e.target.value as ApplicationStatus)}
                            className="text-xs bg-gray-800 border border-gray-700 rounded px-2 py-2 text-gray-300 focus:outline-none focus:border-purple-500"
                        >
                            <option value="Saved">Saved</option>
                            <option value="Applied">Applied</option>
                            <option value="Shortlisted">Shortlisted</option>
                            <option value="Interviewing">Interviewing</option>
                            <option value="Offer Received">Offer Received</option>
                            <option value="Rejected">Rejected</option>
                        </select>
                        <button
                            onClick={handleTrack}
                            className="text-xs flex items-center gap-1 bg-purple-600 text-white hover:bg-purple-500 py-2 px-3 rounded font-bold transition-colors"
                        >
                            <BriefcaseIcon className="w-3.5 h-3.5" /> Track
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
};

export const ChatAnalyzer: React.FC<{ resumeText: string }> = ({ resumeText }) => {
    const [messages, setMessages] = useState<ChatMessage[]>([
        {
            id: 'init',
            role: 'bot',
            type: 'text',
            text: "Hi! To find the perfect jobs for you, I'll analyze your resume along with your GitHub and LinkedIn profiles. Let's start with your GitHub username (e.g. octocat):"
        }
    ]);
    const [inputValue, setInputValue] = useState('');
    const [chatState, setChatState] = useState<'awaiting_github' | 'awaiting_linkedin' | 'awaiting_confirmation' | 'processing' | 'awaiting_company_selection' | 'processing_agents' | 'done'>('awaiting_github');
    
    // Stored context
    const [githubUsername, setGithubUsername] = useState('');
    const [linkedinText, setLinkedinText] = useState('');
    const [combinedProfile, setCombinedProfile] = useState<any>(null);
    
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const addMessage = (msg: Omit<ChatMessage, 'id'>) => {
        setMessages(prev => [...prev, { ...msg, id: Date.now().toString() + Math.random() }]);
    };

    const handleSend = async () => {
        if (!inputValue.trim() && chatState !== 'awaiting_confirmation') return;
        
        const input = inputValue.trim();
        setInputValue('');

        if (chatState === 'awaiting_github') {
            addMessage({ role: 'user', type: 'text', text: input });
            setGithubUsername(input);
            setChatState('awaiting_linkedin');
            setTimeout(() => {
                addMessage({ role: 'bot', type: 'text', text: "Great! Now, please paste the text content from your LinkedIn profile (just press Ctrl+A, Ctrl+C on your profile page and paste it here):" });
            }, 500);
        } 
        else if (chatState === 'awaiting_linkedin') {
            addMessage({ role: 'user', type: 'text', text: "*(LinkedIn Profile Submitted)*" });
            setLinkedinText(input);
            setChatState('awaiting_confirmation');
            setTimeout(() => {
                addMessage({ role: 'bot', type: 'text', text: "Awesome. I'm ready to find jobs matching your resume, GitHub, and LinkedIn. Should I proceed with the live job search?" });
            }, 500);
        }
        else if (chatState === 'awaiting_confirmation') {
            if (input.toLowerCase() === 'no') {
                addMessage({ role: 'user', type: 'text', text: "No" });
                addMessage({ role: 'bot', type: 'text', text: "Okay, let me know if you change your mind!" });
                return;
            }
            
            addMessage({ role: 'user', type: 'text', text: "Yes, please!" });
            setChatState('processing');
            addMessage({ role: 'bot', type: 'loader', text: "Analyzing profiles..." });

            try {
                // 1. Generate Combined Profile via streaming pipeline
                const stream = analyzeProfilesStream(githubUsername, linkedinText, 'text', resumeText);
                let finalState: any = null;
                for await (const event of stream) {
                    if (event.type === 'final_report') {
                        finalState = event.data;
                        setCombinedProfile(finalState);
                    }
                }

                if (!finalState) throw new Error("Could not generate profile analysis.");

                // 2. Run Job Search with full state (combined_profile + career_analysis)
                setMessages(prev => prev.map(m => m.type === 'loader' ? { ...m, text: "Searching for live jobs matching your profile..." } : m));
                const jobResult = await chatJobSearch(finalState);
                
                // Remove loader
                setMessages(prev => prev.filter(m => m.type !== 'loader'));

                const jobs = jobResult.job_recommendations || [];
                if (jobs.length > 0) {
                    addMessage({ role: 'bot', type: 'text', text: `🎯 Found **${jobs.length}** job matches based on your complete profile! You can apply directly or track them for later:` });
                    addMessage({ role: 'bot', type: 'job_list', jobs });
                    
                    // Proceed to company selection
                    setTimeout(() => {
                        addMessage({ role: 'bot', type: 'text', text: "Which company from the above list (or any other) are you targeting for interview prep?" });
                        setChatState('awaiting_company_selection');
                    }, 1000);
                } else {
                    addMessage({ role: 'bot', type: 'text', text: "I couldn't find specific job listings right now, but here are some tips:\n\n• Try searching on LinkedIn, Indeed, or Glassdoor for the roles in your analysis.\n• Check your Tracker tab to manage any jobs you've found.\n• I can still help you find open source projects to boost your profile!" });
                    setChatState('done');
                }
                
            } catch (err) {
                console.error(err);
                setMessages(prev => prev.filter(m => m.type !== 'loader'));
                addMessage({ role: 'bot', type: 'text', text: "Oops, something went wrong during the analysis. Please try again." });
                setChatState('awaiting_confirmation');
            }
        }
        else if (chatState === 'awaiting_company_selection') {
            addMessage({ role: 'user', type: 'text', text: input });
            const targetCompany = input;
            setChatState('processing_agents');
            
            // Run all 4 new agents sequentially
            try {
                // 1. DSA Agent
                addMessage({ role: 'bot', type: 'loader', text: `Fetching DSA questions for ${targetCompany}...` });
                const dsaResult = await chatDSAQuestions(combinedProfile, targetCompany);
                setMessages(prev => prev.filter(m => m.type !== 'loader'));
                
                if (dsaResult.dsa_questions && dsaResult.dsa_questions.length > 0) {
                    addMessage({ role: 'bot', type: 'text', text: `Here are the top DSA questions asked at **${targetCompany}**:` });
                    addMessage({ role: 'bot', type: 'dsa_list', dsa_questions: dsaResult.dsa_questions });
                }
                
                // 2. System Design Agent
                addMessage({ role: 'bot', type: 'loader', text: `Fetching System Design questions for ${targetCompany}...` });
                const sysDesignResult = await chatSystemDesignQuestions(combinedProfile, targetCompany);
                setMessages(prev => prev.filter(m => m.type !== 'loader'));
                
                if (sysDesignResult.system_design_questions && sysDesignResult.system_design_questions.length > 0) {
                    addMessage({ role: 'bot', type: 'text', text: `And here are the most frequent System Design questions:` });
                    addMessage({ role: 'bot', type: 'sysdesign_list', sysdesign_questions: sysDesignResult.system_design_questions });
                }
                
                // 3. Core Subjects Agent
                addMessage({ role: 'bot', type: 'loader', text: `Fetching Core CS Subject questions for ${targetCompany}...` });
                const coreResult = await chatCoreSubjectsQuestions(combinedProfile, targetCompany);
                setMessages(prev => prev.filter(m => m.type !== 'loader'));
                
                if (coreResult.core_subjects_questions && coreResult.core_subjects_questions.length > 0) {
                    addMessage({ role: 'bot', type: 'text', text: `Don't forget Core CS Subjects (OS, DBMS, CN, OOP):` });
                    addMessage({ role: 'bot', type: 'core_subjects_list', core_questions: coreResult.core_subjects_questions });
                }
                
                // 4. Roadmap Agent
                addMessage({ role: 'bot', type: 'loader', text: `Generating a personalized interview roadmap...` });
                const roadmapResult = await chatInterviewRoadmap(combinedProfile, targetCompany);
                setMessages(prev => prev.filter(m => m.type !== 'loader'));
                
                if (roadmapResult.interview_roadmap && roadmapResult.interview_roadmap.length > 0) {
                    addMessage({ role: 'bot', type: 'text', text: `Here is your personalized 4-week interview preparation roadmap for ${targetCompany}:` });
                    addMessage({ role: 'bot', type: 'roadmap_view', roadmap: roadmapResult.interview_roadmap });
                }
                
                setChatState('done');
            } catch (err) {
                console.error(err);
                setMessages(prev => prev.filter(m => m.type !== 'loader'));
                addMessage({ role: 'bot', type: 'text', text: "Sorry, I ran into an issue fetching the interview prep details." });
                setChatState('done');
            }
        }
    };

    const handleFindProjects = async (job: any) => {
        addMessage({ role: 'user', type: 'text', text: `Find open source projects for: ${job.title} at ${job.company_type || job.company}` });
        addMessage({ role: 'bot', type: 'loader', text: "Searching GitHub for relevant open source repositories..." });
        
        try {
            const result = await chatOSSSearch(combinedProfile, job);
            setMessages(prev => prev.filter(m => m.type !== 'loader'));
            addMessage({ role: 'bot', type: 'text', text: `Here are some open source projects you can contribute to that will impress hiring managers for the **${job.title}** role:` });
            addMessage({ role: 'bot', type: 'oss_list', oss_projects: result.oss_recommendations });
        } catch (err) {
            console.error(err);
            setMessages(prev => prev.filter(m => m.type !== 'loader'));
            addMessage({ role: 'bot', type: 'text', text: "Sorry, I couldn't fetch open source projects right now." });
        }
    };

    // Force re-render when tracking changes
    const [trackingVersion, setTrackingVersion] = useState(0);
    const handleTrackChange = () => setTrackingVersion(v => v + 1);

    return (
        <Card className="flex flex-col h-[700px] border-purple-500/30 mt-6">
            {/* Header */}
            <div className="p-4 border-b border-white/10 bg-purple-500/10 flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-purple-500/20 flex items-center justify-center text-purple-400">
                    <BotMessageSquareIcon className="w-5 h-5" />
                </div>
                <div>
                    <h2 className="font-bold text-lg">GitHub + LinkedIn Analyzer</h2>
                    <p className="text-xs text-purple-300/70">Powered by Gemini, JSearch & Google Search</p>
                </div>
            </div>

            {/* Chat Area */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-black/20">
                {messages.map((msg) => (
                    <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[85%] rounded-2xl p-4 ${msg.role === 'user' ? 'bg-purple-600 text-white rounded-br-none' : 'bg-gray-800 text-gray-200 rounded-bl-none border border-gray-700'}`}>
                            
                            {msg.type === 'text' && (
                                <p className="whitespace-pre-wrap text-sm">{msg.text}</p>
                            )}

                            {msg.type === 'loader' && (
                                <div className="flex items-center gap-3">
                                    <div className="w-4 h-4 border-2 border-purple-400 border-t-transparent rounded-full animate-spin"></div>
                                    <p className="text-sm text-purple-400">{msg.text}</p>
                                </div>
                            )}

                            {msg.type === 'job_list' && msg.jobs && (
                                <div className="space-y-4 mt-2">
                                    {msg.jobs.length === 0 ? (
                                        <p className="text-sm text-gray-400 italic">No jobs found. Try refining your profile or check back later.</p>
                                    ) : (
                                        msg.jobs.map((job, idx) => (
                                            <JobCard
                                                key={idx}
                                                job={job}
                                                idx={idx}
                                                onFindProjects={handleFindProjects}
                                                onTrackStatusChange={handleTrackChange}
                                            />
                                        ))
                                    )}
                                </div>
                            )}

                            {msg.type === 'oss_list' && msg.oss_projects && (
                                <div className="space-y-4 mt-2">
                                    {msg.oss_projects.map((proj, idx) => (
                                        <div key={idx} className="bg-black/40 rounded-xl p-4 border border-blue-500/20">
                                            <h3 className="font-bold text-blue-400 mb-1 flex items-center gap-2">
                                                <GithubIcon className="w-4 h-4" /> {proj.name}
                                            </h3>
                                            <p className="text-xs text-gray-400 mb-3">{proj.description}</p>
                                            <div className="bg-blue-500/10 rounded-lg p-3 mb-3">
                                                <p className="text-xs font-semibold text-blue-300 mb-1">Why Contribute?</p>
                                                <p className="text-xs text-blue-100/80">{proj.why_contribute}</p>
                                            </div>
                                            <div className="bg-gray-800/50 rounded-lg p-3 mb-3">
                                                <p className="text-xs font-semibold text-gray-300 mb-1">Getting Started:</p>
                                                <p className="text-xs text-gray-400">{proj.getting_started_advice}</p>
                                            </div>
                                            <a href={proj.url} target="_blank" rel="noreferrer" className="inline-block mt-2 text-xs bg-blue-500 text-white py-1.5 px-3 rounded font-bold hover:bg-blue-600 transition-colors">
                                                View Repository
                                            </a>
                                        </div>
                                    ))}
                                </div>
                            )}
                            
                            {/* DSA Questions */}
                            {msg.type === 'dsa_list' && msg.dsa_questions && (
                                <div className="space-y-4 mt-2">
                                    {msg.dsa_questions.map((q, idx) => (
                                        <div key={idx} className="bg-black/40 rounded-xl p-4 border border-amber-500/30 hover:border-amber-500/50 transition-colors">
                                            <div className="flex justify-between items-start mb-2">
                                                <h3 className="font-bold text-amber-400 mb-1 flex items-center gap-2">
                                                    <CodeIcon className="w-4 h-4" /> {q.title}
                                                </h3>
                                                <span className={`text-xs font-bold px-2 py-1 rounded flex-shrink-0 ml-2 ${
                                                    q.difficulty === 'Easy' ? 'bg-green-500/20 text-green-400' :
                                                    q.difficulty === 'Medium' ? 'bg-yellow-500/20 text-yellow-400' :
                                                    'bg-red-500/20 text-red-400'
                                                }`}>
                                                    {q.difficulty}
                                                </span>
                                            </div>
                                            <div className="flex flex-wrap gap-2 mb-3">
                                                <span className="bg-amber-500/20 text-amber-300 text-xs px-2 py-1 rounded-full">{q.topic}</span>
                                            </div>
                                            <p className="text-xs text-gray-400 mb-3">{q.frequency}</p>
                                            {q.url && (
                                                <a href={q.url} target="_blank" rel="noreferrer" className="inline-block text-xs bg-amber-500/20 text-amber-300 py-1.5 px-3 rounded font-bold hover:bg-amber-500/40 transition-colors">
                                                    Practice Problem
                                                </a>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            )}

                            {/* System Design Questions */}
                            {msg.type === 'sysdesign_list' && msg.sysdesign_questions && (
                                <div className="space-y-4 mt-2">
                                    {msg.sysdesign_questions.map((q, idx) => (
                                        <div key={idx} className="bg-black/40 rounded-xl p-4 border border-teal-500/30 hover:border-teal-500/50 transition-colors">
                                            <div className="flex justify-between items-start mb-2">
                                                <h3 className="font-bold text-teal-400 mb-1 flex items-center gap-2">
                                                    <ServerIcon className="w-4 h-4" /> {q.title}
                                                </h3>
                                                <span className={`text-xs font-bold px-2 py-1 rounded flex-shrink-0 ml-2 ${
                                                    q.difficulty === 'Medium' ? 'bg-yellow-500/20 text-yellow-400' :
                                                    q.difficulty === 'Hard' ? 'bg-orange-500/20 text-orange-400' :
                                                    'bg-red-500/20 text-red-400'
                                                }`}>
                                                    {q.difficulty}
                                                </span>
                                            </div>
                                            <div className="flex flex-wrap gap-2 mb-3">
                                                {q.key_concepts?.map((c: string, cidx: number) => (
                                                    <span key={cidx} className="bg-teal-500/20 text-teal-300 text-xs px-2 py-1 rounded-full">{c}</span>
                                                ))}
                                            </div>
                                            {q.reference_url && (
                                                <a href={q.reference_url} target="_blank" rel="noreferrer" className="inline-block text-xs bg-teal-500/20 text-teal-300 py-1.5 px-3 rounded font-bold hover:bg-teal-500/40 transition-colors">
                                                    Reference Material
                                                </a>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            )}

                            {/* Core Subjects Questions */}
                            {msg.type === 'core_subjects_list' && msg.core_questions && (
                                <div className="space-y-4 mt-2">
                                    {msg.core_questions.map((q, idx) => (
                                        <div key={idx} className="bg-black/40 rounded-xl p-4 border border-emerald-500/30 hover:border-emerald-500/50 transition-colors">
                                            <div className="flex items-center gap-2 mb-2">
                                                <BookOpenIcon className="w-4 h-4 text-emerald-400" />
                                                <span className="bg-emerald-500/20 text-emerald-300 text-xs font-bold px-2 py-1 rounded-full">{q.subject}</span>
                                            </div>
                                            <h3 className="font-semibold text-emerald-100 mb-2">{q.question}</h3>
                                            <div className="bg-emerald-500/10 rounded-lg p-3 mb-3">
                                                <p className="text-xs font-semibold text-emerald-300 mb-1">Hint / Key Concept:</p>
                                                <p className="text-xs text-emerald-100/80">{q.answer_hint}</p>
                                            </div>
                                            <div className="flex flex-wrap gap-2">
                                                {q.topics?.map((t: string, tidx: number) => (
                                                    <span key={tidx} className="text-xs text-gray-500">#{t}</span>
                                                ))}
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}

                            {/* Interview Roadmap */}
                            {msg.type === 'roadmap_view' && msg.roadmap && (
                                <div className="space-y-4 mt-2">
                                    {msg.roadmap.map((week, idx) => (
                                        <div key={idx} className="bg-black/40 rounded-xl p-4 border border-indigo-500/30">
                                            <h3 className="font-bold text-indigo-400 mb-2 flex items-center gap-2">
                                                <MapIcon className="w-4 h-4" /> Week {week.week_number}: {week.title}
                                            </h3>
                                            <div className="flex flex-wrap gap-2 mb-3">
                                                {week.focus_areas?.map((fa: string, faidx: number) => (
                                                    <span key={faidx} className="bg-indigo-500/20 text-indigo-300 text-xs px-2 py-1 rounded-full">{fa}</span>
                                                ))}
                                            </div>
                                            <div className="bg-indigo-500/10 rounded-lg p-3">
                                                <p className="text-xs font-semibold text-indigo-300 mb-2">Milestones:</p>
                                                <ul className="list-disc pl-4 space-y-1">
                                                    {week.milestones?.map((m: string, midx: number) => (
                                                        <li key={midx} className="text-xs text-indigo-100/80">{m}</li>
                                                    ))}
                                                </ul>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}

                        </div>
                    </div>
                ))}
                <div ref={messagesEndRef} />
            </div>

            {/* Input Area */}
            <div className="p-4 border-t border-white/10 bg-black/40 rounded-b-xl">
                <div className="flex gap-2">
                    {chatState === 'awaiting_linkedin' ? (
                        <textarea
                            value={inputValue}
                            onChange={(e) => setInputValue(e.target.value)}
                            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); } }}
                            placeholder="Paste LinkedIn Profile Text..."
                            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-purple-500 text-white resize-none"
                            rows={3}
                            disabled={chatState === 'processing' || chatState === 'processing_agents' as any}
                        />
                    ) : (
                        <input
                            type="text"
                            value={inputValue}
                            onChange={(e) => setInputValue(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
                            placeholder={chatState === 'awaiting_confirmation' ? "Type 'yes' to proceed..." : chatState === 'awaiting_company_selection' ? "Enter company name (e.g., Google)..." : chatState === 'done' ? "Chat complete! Check the Tracker tab." : "Type your message..."}
                            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-purple-500 text-white"
                            disabled={chatState === 'processing' || chatState === 'processing_agents' || chatState === 'done'}
                        />
                    )}
                    <button 
                        onClick={handleSend}
                        disabled={chatState === 'processing' || chatState === 'processing_agents' || chatState === 'done'}
                        className="bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white rounded-lg px-4 flex items-center justify-center transition-colors"
                    >
                        <SendIcon className="w-5 h-5" />
                    </button>
                </div>
            </div>
        </Card>
    );
};
