"""Guardrails for validating bullet rewrites."""
import re
from typing import Optional


def extract_digits(text: str) -> list[str]:
    """Extract all digit sequences from text."""
    # Match numbers including decimals, percentages, etc.
    return re.findall(r'\d+(?:\.\d+)?', text)


def extract_proper_nouns(text: str) -> set[str]:
    """Extract potential proper nouns (capitalized words not at sentence start)."""
    words = text.split()
    proper_nouns = set()
    
    for i, word in enumerate(words):
        # Clean the word of LaTeX commands and punctuation
        clean_word = re.sub(r'[\\{}%$]', '', word)
        clean_word = clean_word.strip('.,;:!?()[]"\'')
        
        if not clean_word:
            continue
            
        # Check if word is capitalized and not at sentence start
        is_sentence_start = i == 0 or (i > 0 and words[i-1].rstrip().endswith(('.', '!', '?')))
        
        if clean_word[0].isupper() and not is_sentence_start:
            # Skip common words that are often capitalized
            common_caps = {'I', 'The', 'A', 'An', 'And', 'Or', 'But', 'In', 'On', 'At', 'To', 'For'}
            if clean_word not in common_caps:
                proper_nouns.add(clean_word)
    
    return proper_nouns


def extract_latex_tokens(text: str) -> set[str]:
    """Extract LaTeX commands and macro usages."""
    tokens = set()
    
    # Find \command patterns
    commands = re.findall(r'\\[a-zA-Z]+', text)
    tokens.update(commands)
    
    # Find {...} groups that look like macro arguments
    braces = re.findall(r'\{[^{}]+\}', text)
    tokens.update(braces)
    
    return tokens


class GuardrailChecker:
    """Check bullet rewrites against guardrail rules."""
    
    def __init__(self, jd_keywords: list[str] = None):
        self.jd_keywords = set(k.upper() for k in (jd_keywords or []))
        # Common acronyms that are allowed
        self.allowed_acronyms = {
            'API', 'REST', 'SQL', 'AWS', 'GCP', 'CI', 'CD', 'UI', 'UX',
            'HTML', 'CSS', 'JS', 'ML', 'AI', 'ETL', 'SDK', 'SaaS', 'PaaS',
            'KPI', 'ROI', 'B2B', 'B2C', 'CRM', 'ERP', 'SEO', 'SEM'
        }
    
    def check_rewrite(
        self, 
        original: str, 
        rewrite: str,
        max_length_increase: float = 0.15
    ) -> tuple[bool, list[str]]:
        """
        Check if a rewrite passes all guardrails.
        
        Returns:
            Tuple of (passed, violations)
        """
        violations = []
        
        # Rule 1: Check digits are preserved
        orig_digits = extract_digits(original)
        new_digits = extract_digits(rewrite)
        if orig_digits != new_digits:
            violations.append(
                f"Digits changed: original has {orig_digits}, rewrite has {new_digits}"
            )
        
        # Rule 2: Check for new proper nouns
        orig_nouns = extract_proper_nouns(original)
        new_nouns = extract_proper_nouns(rewrite)
        added_nouns = new_nouns - orig_nouns
        
        # Filter out allowed additions (JD keywords and common acronyms)
        disallowed_nouns = set()
        for noun in added_nouns:
            noun_upper = noun.upper()
            if noun_upper not in self.jd_keywords and noun_upper not in self.allowed_acronyms:
                disallowed_nouns.add(noun)
        
        if disallowed_nouns:
            violations.append(
                f"New proper nouns added: {disallowed_nouns}"
            )
        
        # Rule 3: Check length increase
        max_length = int(len(original) * (1 + max_length_increase))
        if len(rewrite) > max_length:
            violations.append(
                f"Length exceeded: {len(rewrite)} chars > max {max_length} chars (+{int(max_length_increase*100)}%)"
            )
        
        # Rule 4: Check LaTeX tokens are preserved
        orig_tokens = extract_latex_tokens(original)
        new_tokens = extract_latex_tokens(rewrite)
        
        # Check that original tokens are still present
        missing_tokens = orig_tokens - new_tokens
        if missing_tokens:
            violations.append(
                f"LaTeX tokens removed: {missing_tokens}"
            )
        
        # Check for new LaTeX commands (not brace groups)
        orig_commands = set(t for t in orig_tokens if t.startswith('\\'))
        new_commands = set(t for t in new_tokens if t.startswith('\\'))
        added_commands = new_commands - orig_commands
        if added_commands:
            violations.append(
                f"New LaTeX commands added: {added_commands}"
            )
        
        passed = len(violations) == 0
        return passed, violations
    
    def check_shortening(
        self,
        original: str,
        shortened: str
    ) -> tuple[bool, list[str]]:
        """
        Check if a shortened bullet is valid.
        
        Returns:
            Tuple of (passed, violations)
        """
        violations = []
        
        # Check digits preserved
        orig_digits = extract_digits(original)
        new_digits = extract_digits(shortened)
        if orig_digits != new_digits:
            violations.append(f"Digits changed during shortening")
        
        # Check it's actually shorter
        if len(shortened) >= len(original):
            violations.append(f"Not actually shortened: {len(shortened)} >= {len(original)}")
        
        # Check LaTeX validity
        orig_tokens = extract_latex_tokens(original)
        new_tokens = extract_latex_tokens(shortened)
        missing_tokens = orig_tokens - new_tokens
        
        # Only flag if important tokens are missing (not just formatting)
        important_missing = [t for t in missing_tokens if not t.startswith('{')]
        if important_missing:
            violations.append(f"LaTeX commands removed: {important_missing}")
        
        passed = len(violations) == 0
        return passed, violations
