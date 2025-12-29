'use client';

import { diffWords } from 'diff';

interface DiffViewProps {
  original: string;
  proposed: string;
}

export default function DiffView({ original, proposed }: DiffViewProps) {
  if (original === proposed) {
    return (
      <div className="text-gray-500 italic">No changes</div>
    );
  }

  const diff = diffWords(original, proposed);

  return (
    <div className="font-mono text-sm whitespace-pre-wrap">
      {diff.map((part, index) => {
        if (part.added) {
          return (
            <span key={index} className="bg-green-100 text-green-800">
              {part.value}
            </span>
          );
        }
        if (part.removed) {
          return (
            <span key={index} className="bg-red-100 text-red-800 line-through">
              {part.value}
            </span>
          );
        }
        return <span key={index}>{part.value}</span>;
      })}
    </div>
  );
}
