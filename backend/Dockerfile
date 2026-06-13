# ==============================================================================
# DocInsight Python Backend Dockerfile
# ==============================================================================

# Use official lightweight Python image
FROM python:3.11-slim

# Prevent Python from writing pyc files to disk and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies (Tesseract OCR, English model, and libmagic)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Set container working directory
WORKDIR /app

# Copy requirements and install python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Gunicorn for production WSGI server
RUN pip install --no-cache-dir gunicorn

# Copy all application files
COPY . .

# Create the data storage directory in the container
RUN mkdir -p /app/data

# Expose server port
EXPOSE 8000

# Run Flask backend using Gunicorn with a timeout for heavy document parsing jobs
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "180", "run:app"]
