"""LaTeX compilation with Docker or local fallback."""
import os
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Optional
import fitz  # PyMuPDF

from .config import get_settings


class LaTeXCompiler:
    """Compiler for LaTeX to PDF with Docker or local fallback."""
    
    def __init__(self):
        self.settings = get_settings()
        self.use_docker = self.settings.use_docker and self._docker_available()
    
    def _docker_available(self) -> bool:
        """Check if Docker is available."""
        try:
            result = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def _pdflatex_available(self) -> bool:
        """Check if pdflatex is available locally."""
        try:
            result = subprocess.run(
                ["pdflatex", "--version"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def compile(self, tex_content: str, work_dir: str) -> tuple[bool, str, Optional[str]]:
        """
        Compile LaTeX content to PDF.
        
        Args:
            tex_content: The .tex file content
            work_dir: Directory to use for compilation
        
        Returns:
            Tuple of (success, log, pdf_path)
        """
        # Write the tex file
        tex_path = Path(work_dir) / "resume.tex"
        tex_path.write_text(tex_content)
        
        if self.use_docker:
            return self._compile_docker(work_dir, tex_path)
        elif self._pdflatex_available():
            return self._compile_local(work_dir, tex_path)
        else:
            return False, "No LaTeX compiler available. Install Docker or pdflatex.", None
    
    def _compile_docker(self, work_dir: str, tex_path: Path) -> tuple[bool, str, Optional[str]]:
        """Compile using Docker container."""
        try:
            # Run pdflatex in Docker container
            result = subprocess.run(
                [
                    "docker", "run", "--rm",
                    "-v", f"{work_dir}:/work",
                    "--user", f"{os.getuid()}:{os.getgid()}",
                    "resume-latex",
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-no-shell-escape",
                    "-output-directory=/work",
                    "/work/resume.tex"
                ],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=work_dir
            )
            
            log = result.stdout + result.stderr
            
            # Run twice for references
            subprocess.run(
                [
                    "docker", "run", "--rm",
                    "-v", f"{work_dir}:/work",
                    "--user", f"{os.getuid()}:{os.getgid()}",
                    "resume-latex",
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-no-shell-escape",
                    "-output-directory=/work",
                    "/work/resume.tex"
                ],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=work_dir
            )
            
            pdf_path = Path(work_dir) / "resume.pdf"
            if pdf_path.exists():
                return True, log, str(pdf_path)
            else:
                return False, log, None
                
        except subprocess.TimeoutExpired:
            return False, "Compilation timed out after 60 seconds", None
        except Exception as e:
            return False, f"Docker compilation failed: {str(e)}", None
    
    def _compile_local(self, work_dir: str, tex_path: Path) -> tuple[bool, str, Optional[str]]:
        """Compile using local pdflatex."""
        try:
            # Run pdflatex locally
            result = subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-no-shell-escape",
                    "-output-directory", work_dir,
                    str(tex_path)
                ],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=work_dir
            )
            
            log = result.stdout + result.stderr
            
            # Run twice for references
            subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-no-shell-escape",
                    "-output-directory", work_dir,
                    str(tex_path)
                ],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=work_dir
            )
            
            pdf_path = Path(work_dir) / "resume.pdf"
            if pdf_path.exists():
                return True, log, str(pdf_path)
            else:
                return False, log, None
                
        except subprocess.TimeoutExpired:
            return False, "Compilation timed out after 60 seconds", None
        except Exception as e:
            return False, f"Local compilation failed: {str(e)}", None
    
    def get_page_count(self, pdf_path: str) -> int:
        """Get the number of pages in a PDF using PyMuPDF."""
        try:
            doc = fitz.open(pdf_path)
            count = len(doc)
            doc.close()
            return count
        except Exception:
            return -1


# Singleton instance
_compiler = None

def get_compiler() -> LaTeXCompiler:
    """Get or create the compiler singleton."""
    global _compiler
    if _compiler is None:
        _compiler = LaTeXCompiler()
    return _compiler
