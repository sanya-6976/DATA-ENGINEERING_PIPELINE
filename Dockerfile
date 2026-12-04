FROM python:3.13-slim

# Keep Python output visible in Docker logs.
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set the application working directory.
WORKDIR /app

# Install Python dependencies separately for better build caching.
COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application source code.
COPY src/ ./src/

# Create directories required by the application.
RUN mkdir -p /app/data/rejected /app/logs

# Run the ETL pipeline when the container starts.
CMD ["python", "-m", "src.ingestion.load_customers"]
