import React, { useState } from 'react';
import { Header } from './components/Header';
import { FileUpload } from './components/FileUpload';
import { Loader } from './components/Loader';
import { ResultsDisplay } from './components/ResultsDisplay';
import { AnalysisResult, ProfileIntelligenceResult, AgentActivityEvent } from './types';
import { analyzeResume, analyzeProfilesStream } from './services/geminiService';

type Page = 'upload' | 'results';

const App: React.FC = () => {
  const [page, setPage] = useState<Page>('upload');
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  
  // New state for profile intelligence
  const [profileResult, setProfileResult] = useState<Partial<ProfileIntelligenceResult>>({});
  const [agentLogs, setAgentLogs] = useState<AgentActivityEvent[]>([]);
  
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleAnalyze = async (file: File) => {
    setIsLoading(true);
    setError(null);
    setResumeFile(file);
    setAnalysisResult(null);
    setProfileResult({});
    setAgentLogs([]);
    setPage('upload');

    try {
      // 1. Analyze Resume and get resume_text
      const result = await analyzeResume(file);
      setAnalysisResult(result);
      
      const resumeText = result.resume_text;

      // We only analyze the resume initially.
      // Profile Intelligence and Job Search happen interactively in the Dashboard.

      setPage('results');
    } catch (err: any) {
      console.error(err);
      setError(err.message || "An unexpected error occurred during analysis. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleAnalyzeNew = () => {
    setPage('upload');
    setResumeFile(null);
    setAnalysisResult(null);
    setProfileResult({});
    setAgentLogs([]);
    setError(null);
    setIsLoading(false);
  };

  const handleBackToResults = () => {
      setPage('results');
  }

  const renderContent = () => {
    if (isLoading) {
      return (
        <div className="flex flex-col items-center justify-center space-y-4">
          <Loader />
          {agentLogs.length > 0 && (
            <div className="mt-4 p-4 bg-gray-800/50 rounded-lg text-sm text-gray-300 w-full max-w-md">
              <p className="font-semibold text-purple-400 mb-2">Agent Activity:</p>
              <div className="max-h-32 overflow-y-auto space-y-1">
                {agentLogs.map((log, idx) => (
                  <p key={idx}>[{log.agent}] {log.action}</p>
                ))}
              </div>
            </div>
          )}
        </div>
      );
    }
    if (error) {
      return (
        <div className="text-center bg-red-500/10 p-6 rounded-2xl border border-red-500/30">
          <p className="text-red-400 font-semibold">Analysis Failed</p>
          <p className="mt-2 text-sm text-red-300">{error}</p>
          <button onClick={handleAnalyzeNew} className="mt-6 bg-indigo-500 text-white font-bold py-2 px-4 rounded-lg hover:bg-indigo-600 transition-colors">
            Try Again
          </button>
        </div>
      );
    }

    switch (page) {
      case 'results':
        return analysisResult && resumeFile ? (
          <ResultsDisplay
            analysisResult={analysisResult}
            profileResult={profileResult}
            resumeFile={resumeFile}
            onAnalyzeNew={handleAnalyzeNew}
          />
        ) : null;
      case 'upload':
      default:
        return <FileUpload onAnalyze={handleAnalyze} />;
    }
  };

  return (
    <div className="min-h-screen bg-white dark:bg-gray-900 text-gray-900 dark:text-white font-sans selection:bg-purple-500/30">
      <main className="container mx-auto px-4 py-12 md:py-20">
        <Header />
        
        <div className="mt-8">
          {renderContent()}
        </div>
      </main>
      <footer className="text-center py-6 text-sm text-gray-500">
        <p>Powered by Google Gemini & LangGraph Multi-Agent System</p>
        <p className="mt-2">© NeuroNova-Team-gen-ai-hackathon</p>
      </footer>
    </div>
  );
};

export default App;
