# UAT Automation Framework Docker Image
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    tesseract-ocr \
    tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

# Install Playwright and browsers
RUN pip install playwright && \
    playwright install chromium && \
    playwright install-deps

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create directories for evidence and logs
RUN mkdir -p /app/evidence /app/logs

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV EVIDENCE_DIR=/app/evidence
ENV LOG_DIR=/app/logs
ENV PYTHONPATH=/app

# Default command
CMD ["python", "-m", "uat_automation.main"]
