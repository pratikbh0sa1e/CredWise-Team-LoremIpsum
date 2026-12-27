FROM python:3.11-slim

WORKDIR /app

# Install system dependencies needed for ML packages and compilation
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies first (layer cache — only rebuilds if requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY ai_models/ ./ai_models/
COPY api/ ./api/
COPY config/ ./config/
COPY models/ ./models/
COPY modules/ ./modules/
COPY services/ ./services/

# Copy main application files
COPY server.py .
COPY cache_service.py .
COPY community_models.py .
COPY community_service.py .

# Copy ML model files (included in image for self-contained deployment)
COPY credit_models.pkl .
COPY eligibility_forecasting_models.pkl .

# Copy scraped data used at runtime
COPY scraped_credit_cards.json .
COPY scraped_loans.json .

# Run as non-root user
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080

# Single worker — ML models are not fork-safe with multiple workers
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
