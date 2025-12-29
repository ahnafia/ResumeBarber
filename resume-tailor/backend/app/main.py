"""Main FastAPI application for resume tailoring."""
import os
import tempfile
import shutil
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from .config import get_settings
from .models import (
    ParsedResume, TailorRequest, TailorResponse, BulletChange,
    CompileRequest, CompileResponse, EnforcementAction, JDKeywords
)
from .latex_parser import parse_resume, apply_patches_by_spans
from .openai_client import get_openai_client
from .compiler import get_compiler
from .guardrails import GuardrailChecker
from .storage import get_storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    settings = get_settings()
    if not settings.openai_api_key:
        print("WARNING: OPENAI_API_KEY not set!")
    yield
    # Shutdown - cleanup old jobs
    get_storage().cleanup_old_jobs(0)


app = FastAPI(
    title="Resume Tailor API",
    description="API for tailoring LaTeX resumes to job descriptions",
    version="1.0.0",
    lifespan=lifespan
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",  # Alternative port
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/parse_resume", response_model=ParsedResume)
async def parse_resume_endpoint(
    file: UploadFile = File(None),
    tex_content: str = Form(None)
):
    """Parse a LaTeX resume and extract bullet points."""
    if file:
        content = await file.read()
        tex_content = content.decode('utf-8')
    elif not tex_content:
        raise HTTPException(status_code=400, detail="No resume content provided")
    
    try:
        parsed = parse_resume(tex_content)
        return parsed
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse resume: {str(e)}")


@app.post("/analyze_jd", response_model=JDKeywords)
async def analyze_jd_endpoint(job_description: str = Form(...)):
    """Extract keywords from a job description."""
    try:
        client = get_openai_client()
        keywords = client.extract_jd_keywords(job_description)
        return keywords
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to analyze JD: {str(e)}")


@app.post("/tailor", response_model=TailorResponse)
async def tailor_endpoint(request: TailorRequest):
    """
    Main endpoint: parse, analyze, rewrite, compile, and enforce one page.
    """
    settings = get_settings()
    storage = get_storage()
    
    try:
        client = get_openai_client()
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    # Create job
    job_id = storage.create_job(request.resume_tex)
    
    # Create temp directory for this job
    work_dir = tempfile.mkdtemp(prefix=f"resume_{job_id}_")
    storage.update_job(job_id, work_dir=work_dir)
    
    try:
        # Step 1: Parse resume
        parsed = parse_resume(request.resume_tex)
        
        # Step 2: Analyze JD
        try:
            jd_keywords = client.extract_jd_keywords(request.job_description)
            keyword_list = jd_keywords.keywords
        except Exception as e:
            # Log the full error for debugging
            import traceback
            error_trace = traceback.format_exc()
            print(f"Error extracting keywords: {error_trace}")
            print(f"Error type: {type(e).__name__}")
            print(f"Error message: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Failed to extract keywords from job description: {type(e).__name__}: {str(e)}"
            )
        
        # Step 3: Rewrite bullets
        guardrails = GuardrailChecker(keyword_list)
        proposed_changes: list[BulletChange] = []
        rewrites: dict[str, str] = {}
        
        for bullet in parsed.bullet_spans:
            max_length = int(len(bullet.text) * 1.15)
            
            # Get initial rewrite
            rewrite = client.rewrite_bullet(
                bullet.id,
                bullet.text,
                keyword_list,
                max_length
            )
            
            # Check guardrails
            passed, violations = guardrails.check_rewrite(
                bullet.text,
                rewrite.rewrite,
                max_length_increase=0.15
            )
            
            # Retry if violations
            if not passed and "no_improvement_possible" not in rewrite.risk_flags:
                rewrite = client.retry_rewrite_with_violations(
                    bullet.id,
                    bullet.text,
                    rewrite.rewrite,
                    violations,
                    max_length
                )
                # Check again
                passed, violations = guardrails.check_rewrite(
                    bullet.text,
                    rewrite.rewrite,
                    max_length_increase=0.15
                )
                if not passed:
                    # Fallback to original
                    rewrite.rewrite = bullet.text
                    rewrite.risk_flags.append("guardrail_fallback")
            
            # Calculate relevance score (keyword overlap)
            bullet_words = set(bullet.text.lower().split())
            keyword_words = set(k.lower() for k in keyword_list)
            relevance = len(bullet_words & keyword_words) / max(len(keyword_words), 1)
            
            proposed_changes.append(BulletChange(
                id=bullet.id,
                original=bullet.text,
                proposed=rewrite.rewrite,
                added_keywords=rewrite.added_keywords,
                risk_flags=rewrite.risk_flags,
                accepted=True,
                relevance_score=relevance
            ))
            
            rewrites[bullet.id] = rewrite.rewrite
        
        # Step 4: Apply accepted patches
        tailored_tex = apply_patches_by_spans(
            request.resume_tex,
            parsed.bullet_spans,
            rewrites
        )
        
        # Step 5: Compile
        compiler = get_compiler()
        success, compile_log, pdf_path = compiler.compile(tailored_tex, work_dir)
        
        if not success:
            return TailorResponse(
                job_id=job_id,
                parsed_bullets=parsed.bullet_spans,
                jd_keywords=keyword_list,
                proposed_changes=proposed_changes,
                tailored_tex=tailored_tex,
                compile_success=False,
                compile_log=compile_log,
                page_count=0,
                enforcement_actions=[],
                error="Compilation failed"
            )
        
        # Step 6: Check page count and enforce one page
        page_count = compiler.get_page_count(pdf_path)
        enforcement_actions: list[EnforcementAction] = []
        
        if page_count > 1:
            # Sort bullets by relevance (lowest first)
            sorted_changes = sorted(
                proposed_changes,
                key=lambda c: c.relevance_score
            )
            
            iteration = 0
            max_iterations = settings.max_enforcement_iterations
            
            while page_count > 1 and iteration < max_iterations:
                iteration += 1
                
                # Find a bullet to shorten
                shortened_any = False
                for change in sorted_changes:
                    current_text = rewrites.get(change.id, change.proposed)
                    
                    # Skip if already very short
                    if len(current_text) < 50:
                        continue
                    
                    # Try to shorten
                    shortened = client.shorten_bullet(
                        change.id,
                        current_text,
                        reduction_percent=20
                    )
                    
                    # Validate shortening
                    passed, _ = guardrails.check_shortening(
                        current_text,
                        shortened.shortened
                    )
                    
                    if passed and len(shortened.shortened) < len(current_text):
                        enforcement_actions.append(EnforcementAction(
                            iteration=iteration,
                            action="shorten",
                            bullet_id=change.id,
                            original_length=len(current_text),
                            new_length=len(shortened.shortened),
                            reason=f"Relevance score: {change.relevance_score:.2f}"
                        ))
                        
                        rewrites[change.id] = shortened.shortened
                        shortened_any = True
                        break
                
                if not shortened_any:
                    # Check if we can drop bullets (user option)
                    if request.allow_dropping_bullets:
                        for change in sorted_changes:
                            if change.id in rewrites:
                                enforcement_actions.append(EnforcementAction(
                                    iteration=iteration,
                                    action="drop",
                                    bullet_id=change.id,
                                    original_length=len(rewrites[change.id]),
                                    new_length=0,
                                    reason="Dropped lowest relevance bullet"
                                ))
                                # Remove the bullet (replace with empty)
                                rewrites[change.id] = ""
                                break
                    else:
                        # Cannot shorten further
                        break
                
                # Recompile and check
                tailored_tex = apply_patches_by_spans(
                    request.resume_tex,
                    parsed.bullet_spans,
                    rewrites
                )
                success, compile_log, pdf_path = compiler.compile(tailored_tex, work_dir)
                
                if success:
                    page_count = compiler.get_page_count(pdf_path)
                else:
                    break
        
        # Save final files
        tex_output_path = Path(work_dir) / "tailored_resume.tex"
        tex_output_path.write_text(tailored_tex)
        
        storage.update_job(
            job_id,
            tailored_tex=tailored_tex,
            pdf_path=pdf_path,
            tex_path=str(tex_output_path)
        )
        
        # Update proposed changes with final rewrites
        for change in proposed_changes:
            if change.id in rewrites:
                change.proposed = rewrites[change.id]
        
        return TailorResponse(
            job_id=job_id,
            parsed_bullets=parsed.bullet_spans,
            jd_keywords=keyword_list,
            proposed_changes=proposed_changes,
            tailored_tex=tailored_tex,
            compile_success=success,
            compile_log=compile_log[-5000:],  # Limit log size
            page_count=page_count,
            enforcement_actions=enforcement_actions,
            pdf_url=f"/download/pdf/{job_id}" if pdf_path else None,
            tex_url=f"/download/tex/{job_id}",
            error="Could not enforce one-page limit" if page_count > 1 else None
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        if work_dir and os.path.exists(work_dir):
            shutil.rmtree(work_dir, ignore_errors=True)
        raise
    except Exception as e:
        # Cleanup on error
        if work_dir and os.path.exists(work_dir):
            shutil.rmtree(work_dir, ignore_errors=True)
        # Log the full error for debugging
        import traceback
        error_trace = traceback.format_exc()
        print(f"Unexpected error in tailor endpoint: {error_trace}")
        print(f"Error type: {type(e).__name__}")
        print(f"Error message: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Internal server error: {type(e).__name__}: {str(e)}"
        )


@app.post("/compile", response_model=CompileResponse)
async def compile_endpoint(request: CompileRequest):
    """Compile with specific accepted changes."""
    storage = get_storage()
    job = storage.get_job(request.job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # This would need the original parsed data stored
    # For MVP, just recompile the tailored tex
    compiler = get_compiler()
    work_dir = job.work_dir or tempfile.mkdtemp()
    
    success, compile_log, pdf_path = compiler.compile(job.tailored_tex, work_dir)
    
    if success:
        page_count = compiler.get_page_count(pdf_path)
        storage.update_job(request.job_id, pdf_path=pdf_path)
        
        return CompileResponse(
            success=True,
            pdf_url=f"/download/pdf/{request.job_id}",
            tex_url=f"/download/tex/{request.job_id}",
            page_count=page_count,
            compile_log=compile_log[-5000:]
        )
    else:
        return CompileResponse(
            success=False,
            compile_log=compile_log[-5000:],
            error="Compilation failed"
        )


@app.get("/download/tex/{job_id}")
async def download_tex(job_id: str):
    """Download the tailored .tex file."""
    storage = get_storage()
    job = storage.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.tex_path and os.path.exists(job.tex_path):
        return FileResponse(
            job.tex_path,
            media_type="application/x-tex",
            filename="tailored_resume.tex"
        )
    
    # Return content directly if no file path
    temp_path = Path(tempfile.gettempdir()) / f"tailored_{job_id}.tex"
    temp_path.write_text(job.tailored_tex)
    return FileResponse(
        str(temp_path),
        media_type="application/x-tex",
        filename="tailored_resume.tex"
    )


@app.get("/download/pdf/{job_id}")
async def download_pdf(job_id: str):
    """Download the compiled PDF."""
    storage = get_storage()
    job = storage.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if not job.pdf_path or not os.path.exists(job.pdf_path):
        raise HTTPException(status_code=404, detail="PDF not found - compile first")
    
    return FileResponse(
        job.pdf_path,
        media_type="application/pdf",
        filename="tailored_resume.pdf"
    )
