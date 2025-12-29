'use client';

import { BulletChange } from '@/lib/types';
import DiffView from './DiffView';

interface BulletChangeCardProps {
  change: BulletChange;
  index: number;
  onToggleAccept: (id: string) => void;
}

export default function BulletChangeCard({ 
  change, 
  index, 
  onToggleAccept 
}: BulletChangeCardProps) {
  const hasChanges = change.original !== change.proposed;

  return (
    <div className={`border rounded-lg p-4 ${
      change.accepted ? 'border-green-300 bg-green-50' : 'border-gray-200 bg-gray-50'
    }`}>
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-gray-600">
            Bullet {index + 1}
          </span>
          {change.risk_flags.length > 0 && (
            <div className="flex gap-1">
              {change.risk_flags.map((flag, i) => (
                <span 
                  key={i}
                  className="px-2 py-0.5 text-xs bg-yellow-100 text-yellow-800 rounded"
                >
                  {flag}
                </span>
              ))}
            </div>
          )}
        </div>
        
        <label className="flex items-center gap-2 cursor-pointer">
          <span className={`text-sm ${change.accepted ? 'text-green-600' : 'text-gray-500'}`}>
            {change.accepted ? 'Accepted' : 'Rejected'}
          </span>
          <input
            type="checkbox"
            checked={change.accepted}
            onChange={() => onToggleAccept(change.id)}
            className="w-5 h-5 rounded border-gray-300 text-green-600 focus:ring-green-500"
          />
        </label>
      </div>

      {hasChanges ? (
        <>
          <div className="mb-2">
            <span className="text-xs font-medium text-gray-500 uppercase">Diff</span>
          </div>
          <DiffView original={change.original} proposed={change.proposed} />
          
          {change.added_keywords.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1">
              <span className="text-xs text-gray-500">Keywords added:</span>
              {change.added_keywords.map((kw, i) => (
                <span 
                  key={i}
                  className="px-2 py-0.5 text-xs bg-blue-100 text-blue-800 rounded"
                >
                  {kw}
                </span>
              ))}
            </div>
          )}
        </>
      ) : (
        <div className="text-gray-500 text-sm italic">
          No changes recommended for this bullet
        </div>
      )}

      <div className="mt-2 text-xs text-gray-400">
        Relevance: {(change.relevance_score * 100).toFixed(0)}%
      </div>
    </div>
  );
}
