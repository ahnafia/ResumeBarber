'use client';

import { getDownloadUrl } from '@/lib/api';

interface PDFPreviewProps {
  pdfUrl: string | null;
  pageCount: number;
}

export default function PDFPreview({ pdfUrl, pageCount }: PDFPreviewProps) {
  if (!pdfUrl) {
    return (
      <div className="h-full flex items-center justify-center bg-gray-100 rounded-lg">
        <p className="text-gray-500">No PDF generated yet</p>
      </div>
    );
  }

  const fullUrl = getDownloadUrl(pdfUrl);

  return (
    <div className="h-full flex flex-col">
      <div className="flex items-center justify-between mb-2">
        <span className={`text-sm ${
          pageCount === 1 ? 'text-green-600' : 'text-red-600'
        }`}>
          {pageCount} page{pageCount !== 1 ? 's' : ''} 
          {pageCount > 1 && ' (exceeds limit!)'}
        </span>
      </div>
      <iframe
        src={fullUrl}
        className="flex-1 w-full border rounded-lg"
        title="PDF Preview"
      />
    </div>
  );
}
