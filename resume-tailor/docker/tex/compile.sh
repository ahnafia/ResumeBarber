#!/bin/bash
# compile.sh - Compile LaTeX file to PDF inside Docker container
# Usage: ./compile.sh input.tex output_dir

set -e

INPUT_FILE="$1"
OUTPUT_DIR="$2"

if [ -z "$INPUT_FILE" ] || [ -z "$OUTPUT_DIR" ]; then
    echo "Usage: $0 input.tex output_dir"
    exit 1
fi

# Get the filename without path
BASENAME=$(basename "$INPUT_FILE" .tex)

# Run pdflatex with no shell escape for security
cd /work
pdflatex -interaction=nonstopmode -no-shell-escape -output-directory="$OUTPUT_DIR" "$INPUT_FILE" 2>&1

# Second pass for references if needed
pdflatex -interaction=nonstopmode -no-shell-escape -output-directory="$OUTPUT_DIR" "$INPUT_FILE" 2>&1

echo "Compilation complete: $OUTPUT_DIR/$BASENAME.pdf"
