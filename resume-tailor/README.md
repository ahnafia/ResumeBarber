# Resume Tailor MVP

A web application that tailors LaTeX resumes to job descriptions using AI, with strict one-page enforcement.

## Features

- Upload LaTeX resume (.tex) and job description
- AI-powered bullet point rewriting to match job keywords
- Diff view for accepting/rejecting individual changes
- Strict one-page PDF enforcement
- PDF preview and download

## Architecture

```
/frontend     - Next.js 14 (App Router) + TypeScript + Tailwind
/backend      - Python FastAPI + OpenAI SDK
/docker/tex   - Docker container for LaTeX compilation
/samples      - Sample resume and job description
```

## Prerequisites

- Node.js 18+
- Python 3.10+
- Docker (recommended) OR local TeX Live/pdflatex installation
- OpenAI API key

## Quick Start

### 1. Environment Setup

```bash
# Copy environment file
cp .env.example .env

# Edit .env and add your OpenAI API key
OPENAI_API_KEY=sk-your-key-here
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the backend
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run the development server
npm run dev
```

### 4. LaTeX Compilation (Docker - Recommended)

```bash
cd docker/tex

# Build the Docker image
docker build -t resume-latex .

# The backend will automatically use this image for compilation
```

### 4b. LaTeX Compilation (Local Fallback)

If Docker is not available, install TeX Live locally:

```bash
# macOS
brew install --cask mactex-no-gui

# Ubuntu/Debian
sudo apt-get install texlive-full

# Windows
# Download and install MiKTeX from https://miktex.org/
```

## Usage

1. Open http://localhost:3000
2. Upload a LaTeX resume (.tex file)
3. Paste or upload a job description
4. Click "Generate Tailored Resume"
5. Review proposed changes in the diff view
6. Toggle accept/reject for individual bullets
7. Click "Compile PDF" to generate the final PDF
8. Download the tailored .tex and PDF files

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/parse_resume` | POST | Parse .tex file into bullets |
| `/analyze_jd` | POST | Extract keywords from job description |
| `/tailor` | POST | Full pipeline: parse, analyze, rewrite, compile |
| `/download/tex/{job_id}` | GET | Download tailored .tex file |
| `/download/pdf/{job_id}` | GET | Download compiled PDF |

## Configuration

Environment variables (in `.env`):

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key | Yes |
| `OPENAI_MODEL` | Model to use (default: gpt-4o) | No |
| `USE_DOCKER` | Use Docker for LaTeX (default: true) | No |
| `MAX_ENFORCEMENT_ITERATIONS` | Max iterations for 1-page enforcement (default: 10) | No |

## Constraints

- **One Page Only**: Output PDF is always exactly 1 page
- **No Fabrication**: AI cannot add new claims or change numbers
- **LaTeX Validity**: Preserves all macros, preamble, and formatting
- **Patch-Based**: Only bullet text is modified, never the document structure

## Sample Files

Test the application with the included samples:

- `samples/sample_resume.tex` - A sample LaTeX resume
- `samples/sample_jd.txt` - A sample job description

## Troubleshooting

### LaTeX compilation fails
- Ensure Docker is running, or pdflatex is installed locally
- Check the compile logs in the error panel
- Verify the input .tex file compiles independently

### OpenAI errors
- Verify your API key is correct in `.env`
- Check you have sufficient API credits
- Try a different model if rate-limited

### One-page enforcement fails
- Enable "Allow dropping bullets" if content cannot be shortened enough
- Review which bullets are being shortened in the enforcement log

## License

MIT License
