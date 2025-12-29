"""OpenAI API client for resume tailoring."""
import json
import re
from openai import OpenAI
from pydantic import ValidationError
from .config import get_settings
from .prompts import (
    SYSTEM_PROMPT,
    JD_KEYWORD_EXTRACTION_PROMPT,
    BULLET_REWRITE_PROMPT,
    BULLET_SHORTEN_PROMPT,
    GUARDRAIL_VIOLATION_RETRY_PROMPT,
)
from .models import JDKeywords, BulletRewrite, BulletShorten


class OpenAIClient:
    """Client for OpenAI API calls with validation."""
    
    def __init__(self):
        settings = get_settings()
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY not set in environment")
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
    
    def _call_api(self, user_prompt: str, temperature: float = 0.3) -> str:
        """Make an API call with the system prompt."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                response_format={"type": "json_object"}
            )
            if not response.choices or len(response.choices) == 0:
                raise ValueError("OpenAI API returned no choices")
            content = response.choices[0].message.content
            if content is None:
                raise ValueError("OpenAI API returned None content")
            print(f"OpenAI API response (first 200 chars): {content[:200]}")
            return content
        except Exception as e:
            print(f"Error calling OpenAI API: {type(e).__name__}: {str(e)}")
            raise
    
    def _parse_json(self, text: str) -> dict:
        """Parse JSON from response, handling common issues."""
        if not text:
            raise ValueError("Empty response from API")
        
        # Remove markdown code blocks if present
        text = re.sub(r'^```json\s*', '', text.strip(), flags=re.MULTILINE)
        text = re.sub(r'\s*```$', '', text.strip(), flags=re.MULTILINE)
        
        # Remove leading/trailing whitespace and newlines
        text = text.strip()
        
        # Try to find JSON object in the text if there's extra content
        # Look for first { and last }
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            text = text[start_idx:end_idx + 1]
        
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            # Log the problematic text for debugging
            print(f"JSON parsing error: {e}")
            print(f"Problematic text (first 500 chars): {text[:500]}")
            raise
    
    def extract_jd_keywords(self, job_description: str) -> JDKeywords:
        """Extract keywords from a job description."""
        prompt = JD_KEYWORD_EXTRACTION_PROMPT.format(
            job_description=job_description
        )
        
        response = self._call_api(prompt)
        
        data = None
        try:
            data = self._parse_json(response)
            print(f"Parsed JSON data: {data}")  # Debug log
            
            # Ensure keywords field exists and is a list
            if "keywords" not in data:
                raise ValueError(f"Response missing 'keywords' field. Keys found: {list(data.keys())}")
            if not isinstance(data.get("keywords"), list):
                raise ValueError(f"'keywords' must be a list, got {type(data.get('keywords'))}: {data.get('keywords')}")
            
            # Ensure categories is a dict if present
            if "categories" in data and not isinstance(data.get("categories"), dict):
                # Convert to dict if it's not
                data["categories"] = {}
            
            return JDKeywords(**data)
        except ValidationError as ve:
            # Handle Pydantic validation errors specifically
            print(f"Pydantic validation error: {ve}")
            print(f"Errors: {ve.errors()}")
            print(f"Data that failed validation: {data}")
            error_details = str(ve.errors()) if hasattr(ve, 'errors') else str(ve)
            raise ValueError(f"Invalid data structure from OpenAI: {error_details}") from ve
        except Exception as e:
            # Log the error for debugging
            print(f"Error parsing JD keywords: {type(e).__name__}: {e}")
            print(f"Response content (full): {response}")
            print(f"Response type: {type(response)}")
            
            # Retry once on parse failure
            try:
                print("Retrying with clearer prompt...")
                response = self._call_api(prompt + "\n\nREMINDER: Return ONLY valid JSON with 'keywords' as a list.")
                data = self._parse_json(response)
                print(f"Retry parsed JSON data: {data}")  # Debug log
                
                if "keywords" not in data:
                    raise ValueError(f"Retry response also missing 'keywords' field. Keys found: {list(data.keys())}")
                if not isinstance(data.get("keywords"), list):
                    raise ValueError(f"Retry: 'keywords' must be a list, got {type(data.get('keywords'))}: {data.get('keywords')}")
                
                if "categories" in data and not isinstance(data.get("categories"), dict):
                    data["categories"] = {}
                
                return JDKeywords(**data)
            except ValidationError as ve:
                print(f"Retry Pydantic validation error: {ve}")
                print(f"Retry errors: {ve.errors()}")
                print(f"Retry data that failed validation: {data}")
                raise ValueError(f"Invalid data structure from OpenAI (retry): {ve.errors()}") from ve
            except Exception as retry_error:
                print(f"Retry also failed: {type(retry_error).__name__}: {retry_error}")
                print(f"Retry response content: {response}")
                # Re-raise with more context
                raise ValueError(
                    f"Failed to parse keywords from OpenAI response. "
                    f"Original error: {type(e).__name__}: {str(e)}. "
                    f"Retry error: {type(retry_error).__name__}: {str(retry_error)}"
                ) from retry_error
    
    def rewrite_bullet(
        self, 
        bullet_id: str,
        original_bullet: str, 
        keywords: list[str],
        max_length: int
    ) -> BulletRewrite:
        """Rewrite a bullet point to incorporate keywords."""
        prompt = BULLET_REWRITE_PROMPT.format(
            original_bullet=original_bullet,
            keywords=", ".join(keywords[:10]),  # Top 10 keywords
            max_length=max_length,
            bullet_id=bullet_id
        )
        
        response = self._call_api(prompt)
        
        try:
            data = self._parse_json(response)
            # Validate required fields
            if "id" not in data or "rewrite" not in data:
                raise ValueError("Response missing required fields 'id' or 'rewrite'")
            return BulletRewrite(**data)
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            # Retry once
            print(f"Error parsing bullet rewrite: {e}")
            print(f"Response content: {response[:500] if response else 'None'}")
            try:
                response = self._call_api(prompt + "\n\nREMINDER: Return ONLY valid JSON with 'id' and 'rewrite' fields.")
                data = self._parse_json(response)
                if "id" not in data or "rewrite" not in data:
                    raise ValueError("Retry response also missing required fields")
                return BulletRewrite(**data)
            except Exception as retry_error:
                print(f"Retry also failed: {retry_error}")
                # Fallback to original
                return BulletRewrite(
                    id=bullet_id,
                    rewrite=original_bullet,
                    added_keywords=[],
                    risk_flags=["parse_error"]
                )
    
    def retry_rewrite_with_violations(
        self,
        bullet_id: str,
        original_bullet: str,
        previous_attempt: str,
        violations: list[str],
        max_length: int
    ) -> BulletRewrite:
        """Retry a rewrite after guardrail violations."""
        prompt = GUARDRAIL_VIOLATION_RETRY_PROMPT.format(
            original_bullet=original_bullet,
            previous_attempt=previous_attempt,
            violations="\n".join(f"- {v}" for v in violations),
            max_length=max_length,
            bullet_id=bullet_id
        )
        
        response = self._call_api(prompt, temperature=0.2)
        
        try:
            data = self._parse_json(response)
            return BulletRewrite(**data)
        except (json.JSONDecodeError, ValueError):
            # If retry fails, return original
            return BulletRewrite(
                id=bullet_id,
                rewrite=original_bullet,
                added_keywords=[],
                risk_flags=["retry_failed"]
            )
    
    def shorten_bullet(
        self,
        bullet_id: str,
        bullet_text: str,
        reduction_percent: int = 20
    ) -> BulletShorten:
        """Shorten a bullet for one-page enforcement."""
        target_length = int(len(bullet_text) * (1 - reduction_percent / 100))
        
        prompt = BULLET_SHORTEN_PROMPT.format(
            bullet_text=bullet_text,
            reduction_percent=reduction_percent,
            target_length=target_length,
            bullet_id=bullet_id
        )
        
        response = self._call_api(prompt, temperature=0.2)
        
        try:
            data = self._parse_json(response)
            return BulletShorten(**data)
        except (json.JSONDecodeError, ValueError):
            # If shorten fails, return original
            return BulletShorten(
                id=bullet_id,
                shortened=bullet_text,
                chars_removed=0
            )


# Singleton instance
_client = None

def get_openai_client() -> OpenAIClient:
    """Get or create the OpenAI client singleton."""
    global _client
    if _client is None:
        _client = OpenAIClient()
    return _client
