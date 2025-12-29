"""OpenAI prompt templates for resume tailoring."""

# System prompt used for ALL OpenAI calls - enforces strict rules
SYSTEM_PROMPT = """You are an expert resume tailoring assistant. You help optimize resume bullet points to better match job descriptions while strictly following these rules:

ABSOLUTE RULES - NEVER VIOLATE:
1. NO FABRICATION: Never invent new claims, accomplishments, skills, or facts. Only rephrase existing content.
2. PRESERVE DIGITS EXACTLY: All numbers, percentages, and metrics must remain exactly the same (e.g., "40%" stays "40%", "2 million" stays "2 million").
3. PRESERVE DATES: All dates and time periods must remain unchanged.
4. PRESERVE COMPANY/ORGANIZATION NAMES: Do not change any company, organization, or institution names.
5. PRESERVE PROPER NOUNS: Keep all proper nouns (people, places, products) exactly as written.
6. LATEX VALIDITY: Preserve all LaTeX commands (anything starting with \\), macros, and special characters. Do not add new LaTeX commands.
7. CONCISENESS: Keep bullets concise and ATS-friendly. Prefer action verbs.
8. JSON OUTPUT: When requested, output ONLY valid JSON with no additional text or markdown formatting.

Your goal is to rephrase bullet points to naturally incorporate relevant keywords from the job description, making the resume more likely to pass ATS systems and resonate with hiring managers, WITHOUT changing the factual content."""


# Prompt for extracting keywords from job description
JD_KEYWORD_EXTRACTION_PROMPT = """Analyze the following job description and extract the top 20 most important keywords and phrases that a resume should include to be a strong match.

Focus on:
- Technical skills and tools
- Methodologies and practices
- Key responsibilities
- Industry-specific terminology
- Action verbs that indicate desired experience

Return ONLY a valid JSON object in this exact format:
{{
    "keywords": ["keyword1", "keyword2", ...],
    "categories": {{
        "technical_skills": ["skill1", "skill2", ...],
        "tools": ["tool1", "tool2", ...],
        "practices": ["practice1", "practice2", ...],
        "soft_skills": ["skill1", "skill2", ...]
    }}
}}

Job Description:
{job_description}"""


# Prompt for rewriting a bullet point
BULLET_REWRITE_PROMPT = """Rewrite the following resume bullet point to better incorporate relevant keywords from the job description, while strictly following ALL rules.

ORIGINAL BULLET:
{original_bullet}

JOB DESCRIPTION KEYWORDS TO INCORPORATE (if naturally relevant):
{keywords}

RULES (MUST FOLLOW):
1. Keep ALL numbers/metrics exactly the same
2. Keep ALL dates exactly the same  
3. Keep ALL company/organization names exactly the same
4. Keep ALL proper nouns exactly the same
5. Preserve ALL LaTeX commands (\\textbf, \\%, etc.)
6. Do NOT add new facts or claims
7. Maximum length: {max_length} characters (original + 15%)
8. Use strong action verbs
9. Make it ATS-friendly

Return ONLY a valid JSON object in this exact format:
{{
    "id": "{bullet_id}",
    "rewrite": "The rewritten bullet text here",
    "added_keywords": ["keyword1", "keyword2"],
    "risk_flags": []
}}

If you cannot improve the bullet without violating rules, return the original text unchanged and set risk_flags to ["no_improvement_possible"]."""


# Prompt for shortening a bullet (used in one-page enforcement)
BULLET_SHORTEN_PROMPT = """Shorten the following resume bullet point to reduce its length while preserving all key information.

CURRENT BULLET:
{bullet_text}

TARGET: Reduce length by approximately {reduction_percent}% (aim for ~{target_length} characters)

RULES (MUST FOLLOW):
1. Keep ALL numbers/metrics exactly the same
2. Keep ALL dates exactly the same
3. Keep ALL company/organization names exactly the same
4. Keep ALL proper nouns exactly the same
5. Preserve ALL LaTeX commands
6. Do NOT remove key achievements or impacts
7. Use concise language and remove filler words
8. Combine phrases where possible

Return ONLY a valid JSON object in this exact format:
{{
    "id": "{bullet_id}",
    "shortened": "The shortened bullet text here",
    "chars_removed": <number>
}}"""


# Retry prompt when guardrails are violated
GUARDRAIL_VIOLATION_RETRY_PROMPT = """Your previous response violated one or more rules. Please try again with a compliant rewrite.

ORIGINAL BULLET:
{original_bullet}

YOUR PREVIOUS ATTEMPT:
{previous_attempt}

VIOLATIONS DETECTED:
{violations}

RULES YOU MUST FOLLOW:
1. Keep ALL numbers/metrics exactly the same as the original (e.g., if original says "40%", output must say "40%")
2. Keep ALL dates exactly the same
3. Keep ALL company/organization names exactly the same
4. Keep ALL proper nouns exactly the same
5. Preserve ALL LaTeX commands (anything starting with \\)
6. Do NOT add new facts, claims, or proper nouns not in the original
7. Maximum length: {max_length} characters
8. Output must be valid LaTeX

Return ONLY a valid JSON object in this exact format:
{{
    "id": "{bullet_id}",
    "rewrite": "The compliant rewritten bullet text here",
    "added_keywords": ["keyword1", "keyword2"],
    "risk_flags": []
}}

If you absolutely cannot rewrite without violating rules, return the original text unchanged."""
