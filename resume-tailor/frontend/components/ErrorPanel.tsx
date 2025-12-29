'use client';

import { EnforcementAction } from '@/lib/types';

interface ErrorPanelProps {
  error: string | null;
  compileLog: string;
  enforcementActions: EnforcementAction[];
  isOpen: boolean;
  onToggle: () => void;
}

export default function ErrorPanel({ 
  error, 
  compileLog, 
  enforcementActions,
  isOpen,
  onToggle
}: ErrorPanelProps) {
  const hasContent = error || compileLog || enforcementActions.length > 0;

  if (!hasContent) return null;

  return (
    <div className="border rounded-lg overflow-hidden">
      <button
        onClick={onToggle}
        className="w-full px-4 py-2 bg-gray-100 text-left flex items-center justify-between hover:bg-gray-200"
      >
        <span className="font-medium">
          {error ? '⚠️ Errors & Logs' : '📋 Compile Logs'}
        </span>
        <span>{isOpen ? '▼' : '▶'}</span>
      </button>

      {isOpen && (
        <div className="p-4 space-y-4 max-h-80 overflow-y-auto">
          {error && (
            <div className="bg-red-50 border border-red-200 rounded p-3">
              <h4 className="font-medium text-red-800 mb-1">Error</h4>
              <p className="text-red-700 text-sm">{error}</p>
            </div>
          )}

          {enforcementActions.length > 0 && (
            <div className="bg-yellow-50 border border-yellow-200 rounded p-3">
              <h4 className="font-medium text-yellow-800 mb-2">
                One-Page Enforcement Actions
              </h4>
              <ul className="text-sm text-yellow-700 space-y-1">
                {enforcementActions.map((action, i) => (
                  <li key={i}>
                    [{action.iteration}] {action.action} {action.bullet_id}: 
                    {action.original_length} → {action.new_length} chars 
                    ({action.reason})
                  </li>
                ))}
              </ul>
            </div>
          )}

          {compileLog && (
            <div className="bg-gray-50 border border-gray-200 rounded p-3">
              <h4 className="font-medium text-gray-800 mb-2">Compile Log</h4>
              <pre className="text-xs text-gray-600 overflow-x-auto whitespace-pre-wrap font-mono">
                {compileLog.slice(-2000)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
