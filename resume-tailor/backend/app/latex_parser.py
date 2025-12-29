"""LaTeX resume parser with robust bullet extraction."""
import re
from typing import Optional
from .models import BulletSpan, ParsedResume


class LaTeXParser:
    """Parser for extracting bullet points from LaTeX resumes."""
    
    def __init__(self, tex_content: str):
        self.content = tex_content
        self.pos = 0
        self.bullets: list[BulletSpan] = []
        self.bullet_counter = 0
    
    def parse(self) -> ParsedResume:
        """Parse the LaTeX content and extract bullet spans."""
        self._find_all_bullets()
        return ParsedResume(
            full_text=self.content,
            bullet_spans=self.bullets
        )
    
    def _find_all_bullets(self):
        """Find all bullet points using a state machine approach."""
        # Find all itemize/enumerate environments
        env_pattern = r'\\begin\{(itemize|enumerate)\}'
        
        for match in re.finditer(env_pattern, self.content):
            env_name = match.group(1)
            env_start = match.end()
            
            # Find the matching \end{...}
            env_end = self._find_matching_end(env_start, env_name)
            if env_end == -1:
                continue
            
            # Extract bullets from this environment
            env_content = self.content[env_start:env_end]
            self._extract_bullets_from_env(env_content, env_start)
    
    def _find_matching_end(self, start: int, env_name: str) -> int:
        """Find the matching \\end{env_name}, handling nested environments."""
        depth = 1
        pos = start
        begin_pattern = re.compile(r'\\begin\{' + env_name + r'\}')
        end_pattern = re.compile(r'\\end\{' + env_name + r'\}')
        
        while pos < len(self.content) and depth > 0:
            # Find next begin or end
            begin_match = begin_pattern.search(self.content, pos)
            end_match = end_pattern.search(self.content, pos)
            
            if end_match is None:
                return -1
            
            if begin_match and begin_match.start() < end_match.start():
                depth += 1
                pos = begin_match.end()
            else:
                depth -= 1
                if depth == 0:
                    return end_match.start()
                pos = end_match.end()
        
        return -1
    
    def _extract_bullets_from_env(self, env_content: str, offset: int):
        """Extract bullet items from an environment's content."""
        # Find all \item occurrences
        item_pattern = re.compile(r'\\item\s*')
        matches = list(item_pattern.finditer(env_content))
        
        for i, match in enumerate(matches):
            item_start = match.end()  # Position right after \item
            
            # Determine where this item ends
            if i + 1 < len(matches):
                # Next \item starts the next bullet
                item_end = matches[i + 1].start()
            else:
                # Last item - goes to end of environment
                item_end = len(env_content)
            
            # Extract the bullet text
            bullet_text = env_content[item_start:item_end]
            
            # Check if this leads into a nested environment (sub-bullets)
            # If so, we only want the text before the nested env
            nested_begin = re.search(r'\\begin\{(itemize|enumerate)\}', bullet_text)
            if nested_begin:
                bullet_text = bullet_text[:nested_begin.start()]
            
            # Clean up the bullet text
            bullet_text = self._clean_bullet_text(bullet_text)
            
            if bullet_text.strip():  # Only add non-empty bullets
                self.bullet_counter += 1
                self.bullets.append(BulletSpan(
                    id=f"bullet_{self.bullet_counter}",
                    start=offset + item_start,
                    end=offset + item_start + len(bullet_text),
                    text=bullet_text
                ))
    
    def _clean_bullet_text(self, text: str) -> str:
        """Clean up bullet text while preserving LaTeX commands."""
        # Remove trailing whitespace and newlines, but preserve content
        text = text.rstrip()
        
        # Handle common ending patterns
        # Remove trailing \end{...} if present (shouldn't be in bullet)
        text = re.sub(r'\\end\{[^}]+\}\s*$', '', text)
        
        return text
    
    def _count_braces(self, text: str) -> tuple[int, int]:
        """Count open and close braces, ignoring escaped ones."""
        opens = 0
        closes = 0
        i = 0
        while i < len(text):
            if i > 0 and text[i-1] == '\\':
                i += 1
                continue
            if text[i] == '{':
                opens += 1
            elif text[i] == '}':
                closes += 1
            i += 1
        return opens, closes


def parse_resume(tex_content: str) -> ParsedResume:
    """Parse a LaTeX resume and extract bullet spans."""
    parser = LaTeXParser(tex_content)
    return parser.parse()


def apply_patches(original_tex: str, patches: list[tuple[str, str, str]]) -> str:
    """
    Apply text patches to the original LaTeX.
    
    Args:
        original_tex: The original .tex content
        patches: List of (bullet_id, original_text, new_text) tuples
    
    Returns:
        The patched .tex content
    """
    result = original_tex
    
    # Sort patches by position in reverse order to maintain indices
    # We need to find each original text and replace it
    for bullet_id, original_text, new_text in patches:
        if original_text != new_text:
            # Find and replace the original text
            # Be careful to only replace the exact occurrence
            result = result.replace(original_text, new_text, 1)
    
    return result


def apply_patches_by_spans(
    original_tex: str, 
    bullet_spans: list[BulletSpan],
    rewrites: dict[str, str]
) -> str:
    """
    Apply rewrites using the original span positions.
    
    Args:
        original_tex: The original .tex content
        bullet_spans: List of BulletSpan with positions
        rewrites: Dict mapping bullet_id to new text
    
    Returns:
        The patched .tex content
    """
    # Sort spans by start position in reverse order
    sorted_spans = sorted(bullet_spans, key=lambda s: s.start, reverse=True)
    
    result = original_tex
    for span in sorted_spans:
        if span.id in rewrites:
            new_text = rewrites[span.id]
            # Replace the text at the span position
            result = result[:span.start] + new_text + result[span.end:]
    
    return result
