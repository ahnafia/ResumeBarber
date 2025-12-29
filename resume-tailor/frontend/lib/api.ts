// API client for backend communication

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function tailorResume(
  resumeTex: string,
  jobDescription: string,
  allowDroppingBullets: boolean = false
): Promise<Response> {
  const response = await fetch(`${API_BASE}/tailor`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      resume_tex: resumeTex,
      job_description: jobDescription,
      allow_dropping_bullets: allowDroppingBullets,
    }),
  });
  return response;
}

export async function compileResume(
  jobId: string,
  acceptedBulletIds: string[]
): Promise<Response> {
  const response = await fetch(`${API_BASE}/compile`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      job_id: jobId,
      accepted_bullet_ids: acceptedBulletIds,
    }),
  });
  return response;
}

export function getDownloadUrl(path: string): string {
  return `${API_BASE}${path}`;
}
