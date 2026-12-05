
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

# Create a dedicated, unprivileged application user.
# UID/GID 10001 provide a predictable container identity.
RUN groupadd --gid 10001 etl \
    && useradd \
        --uid 10001 \
        --gid etl \
        --no-create-home \
        --shell /usr/sbin/nologin \
        etl

# Create required directories and grant the application user access.
RUN mkdir -p /app/data/rejected /app/logs \
    && chown -R etl:etl /app/data/rejected /app/logs

# Run the ETL application without root privileges.
USER etl

# Run the ETL pipeline when the container starts.
CMD ["python", "-m", "src.ingestion.load_customers"]
