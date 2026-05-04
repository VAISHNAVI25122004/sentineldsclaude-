# Use a slim python image for minimal footprint
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Non-interactive mode, disable bytecode compilation, unbuffer stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

# Install core build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies securely
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download explicitly required spaCy models during build phase
# (prevents spiking RAM / incurring latency on first request)
RUN python -m spacy download en_core_web_sm

# Copy the rest of the application files
COPY . .

# Expose backend port
EXPOSE 8000

# COMMAND EXECUTION
# Using Uvicorn explicitly constrained to 1 worker so it doesn't OOM crash free tier instances
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
