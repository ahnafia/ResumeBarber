// Types matching backend models

export interface BulletSpan {
  id: string;
  start: number;
  end: number;
  text: string;
}

export interface BulletChange {
  id: string;
  original: string;
  proposed: string;
  added_keywords: string[];
  risk_flags: string[];
  accepted: boolean;
  relevance_score: number;
}

export interface EnforcementAction {
  iteration: number;
  action: string;
  bullet_id: string;
  original_length: number;
  new_length: number;
  reason: string;
}

export interface TailorResponse {
  job_id: string;
  parsed_bullets: BulletSpan[];
  jd_keywords: string[];
  proposed_changes: BulletChange[];
  tailored_tex: string;
  compile_success: boolean;
  compile_log: string;
  page_count: number;
  enforcement_actions: EnforcementAction[];
  pdf_url: string | null;
  tex_url: string | null;
  error: string | null;
}

export interface CompileResponse {
  success: boolean;
  pdf_url: string | null;
  tex_url: string | null;
  page_count: number;
  compile_log: string;
  error: string | null;
}
