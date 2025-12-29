FROM debian:bookworm-slim

# Install TeX Live and required packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    texlive-latex-base \
    texlive-latex-extra \
    texlive-fonts-recommended \
    texlive-fonts-extra \
    texlive-latex-recommended \
    latexmk \
    && rm -rf /var/lib/apt/lists/*

# Create working directory
WORKDIR /work

# Create non-root user for security
RUN useradd -m -s /bin/bash texuser
USER texuser

# Default command
CMD ["pdflatex", "--help"]
