'use client';

import { useState, useCallback } from 'react';
import { TailorResponse, BulletChange } from '@/lib/types';
import { tailorResume, getDownloadUrl } from '@/lib/api';
import BulletChangeCard from '@/components/BulletChangeCard';
import PDFPreview from '@/components/PDFPreview';
import ErrorPanel from '@/components/ErrorPanel';

export default function Home() {
  const [resumeTex, setResumeTex] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [allowDroppingBullets, setAllowDroppingBullets] = useState(false);
  
  const [result, setResult] = useState<TailorResponse | null>(null);
  const [changes, setChanges] = useState<BulletChange[]>([]);
  
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showLogs, setShowLogs] = useState(false);

  const handleFileUpload = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (event) => {
        const content = event.target?.result as string;
        setResumeTex(content);
      };
      reader.readAsText(file);
    }
  }, []);

  const handleJdFileUpload = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (event) => {
        const content = event.target?.result as string;
        setJobDescription(content);
      };
      reader.readAsText(file);
    }
  }, []);

  const handleTailor = useCallback(async () => {
    if (!resumeTex.trim() || !jobDescription.trim()) {
      setError('Please provide both a resume and job description');
      return;
    }

    setIsLoading(true);
    setError(null);
    setResult(null);
    setChanges([]);

    try {
      const response = await tailorResume(resumeTex, jobDescription, allowDroppingBullets);
      
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || 'Failed to tailor resume');
      }

      const data: TailorResponse = await response.json();
      setResult(data);
      setChanges(data.proposed_changes);
      
      if (data.error) {
        setError(data.error);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setIsLoading(false);
    }
  }, [resumeTex, jobDescription, allowDroppingBullets]);

  const handleToggleAccept = useCallback((id: string) => {
    setChanges(prev => prev.map(c => 
      c.id === id ? { ...c, accepted: !c.accepted } : c
    ));
  }, []);

  const acceptedCount = changes.filter(c => c.accepted).length;
  const changedCount = changes.filter(c => c.original !== c.proposed).length;

  return (
    <main className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 py-8">
        <header className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Resume Tailor</h1>
          <p className="text-gray-600 mt-1">
            Tailor your LaTeX resume to match job descriptions using AI
          </p>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left Column - Inputs */}
          <div className="space-y-6">
            {/* Resume Upload */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold mb-4">Resume (.tex)</h2>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Upload LaTeX file
                  </label>
                  <input
                    type="file"
                    accept=".tex"
                    onChange={handleFileUpload}
                    className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Or paste content
                  </label>
                  <textarea
                    value={resumeTex}
                    onChange={(e) => setResumeTex(e.target.value)}
                    placeholder="Paste your LaTeX resume here..."
                    className="w-full h-40 p-3 border rounded-lg font-mono text-sm resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>
            </div>

            {/* Job Description */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold mb-4">Job Description</h2>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Upload text file (optional)
                  </label>
                  <input
                    type="file"
                    accept=".txt,.md"
                    onChange={handleJdFileUpload}
                    className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Or paste job description
                  </label>
                  <textarea
                    value={jobDescription}
                    onChange={(e) => setJobDescription(e.target.value)}
                    placeholder="Paste the job description here..."
                    className="w-full h-40 p-3 border rounded-lg text-sm resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>
            </div>

            {/* Options & Generate Button */}
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex items-center justify-between">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={allowDroppingBullets}
                    onChange={(e) => setAllowDroppingBullets(e.target.checked)}
                    className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-700">
                    Allow dropping bullets for 1-page enforcement
                  </span>
                </label>

                <button
                  onClick={handleTailor}
                  disabled={isLoading || !resumeTex.trim() || !jobDescription.trim()}
                  className="px-6 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {isLoading ? 'Generating...' : 'Generate Tailored Resume'}
                </button>
              </div>
            </div>

            {/* Keywords */}
            {result && result.jd_keywords.length > 0 && (
              <div className="bg-white rounded-lg shadow p-6">
                <h2 className="text-lg font-semibold mb-3">Extracted Keywords</h2>
                <div className="flex flex-wrap gap-2">
                  {result.jd_keywords.map((kw, i) => (
                    <span 
                      key={i}
                      className="px-2 py-1 text-sm bg-blue-100 text-blue-800 rounded"
                    >
                      {kw}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Right Column - Results */}
          <div className="space-y-6">
            {/* PDF Preview */}
            <div className="bg-white rounded-lg shadow p-6" style={{ height: '500px' }}>
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold">PDF Preview</h2>
                {result && (
                  <div className="flex gap-2">
                    {result.tex_url && (
                      <a
                        href={getDownloadUrl(result.tex_url)}
                        download="tailored_resume.tex"
                        className="px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded hover:bg-gray-200"
                      >
                        Download .tex
                      </a>
                    )}
                    {result.pdf_url && (
                      <a
                        href={getDownloadUrl(result.pdf_url)}
                        download="tailored_resume.pdf"
                        className="px-3 py-1 text-sm bg-green-100 text-green-700 rounded hover:bg-green-200"
                      >
                        Download PDF
                      </a>
                    )}
                  </div>
                )}
              </div>
              <div className="h-[calc(100%-3rem)]">
                <PDFPreview 
                  pdfUrl={result?.pdf_url || null}
                  pageCount={result?.page_count || 0}
                />
              </div>
            </div>

            {/* Error Panel */}
            {result && (
              <ErrorPanel
                error={result.error}
                compileLog={result.compile_log}
                enforcementActions={result.enforcement_actions}
                isOpen={showLogs}
                onToggle={() => setShowLogs(!showLogs)}
              />
            )}

            {/* Global Error */}
            {error && !result && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <p className="text-red-700">{error}</p>
              </div>
            )}
          </div>
        </div>

        {/* Proposed Changes */}
        {changes.length > 0 && (
          <div className="mt-8">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold">
                Proposed Changes ({changedCount} modified, {acceptedCount} accepted)
              </h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {changes.map((change, index) => (
                <BulletChangeCard
                  key={change.id}
                  change={change}
                  index={index}
                  onToggleAccept={handleToggleAccept}
                />
              ))}
            </div>
          </div>
        )}

        {/* Loading Overlay */}
        {isLoading && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-8 text-center">
              <div className="animate-spin w-12 h-12 border-4 border-blue-600 border-t-transparent rounded-full mx-auto mb-4"></div>
              <p className="text-lg font-medium">Tailoring your resume...</p>
              <p className="text-sm text-gray-500 mt-1">This may take a minute</p>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
