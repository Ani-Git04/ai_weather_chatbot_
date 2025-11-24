# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Cloud Run provides PORT env var, but we'll default to 8000
# Update run.py to use PORT env var if available
ENV HOST=0.0.0.0

# Run the application
# Use Python script which handles PORT env var from Cloud Run
CMD ["python", "run.py"]

