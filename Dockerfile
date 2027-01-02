# Step 1: build the front end.
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Step 2: the Python server, which also serves the built front end.
FROM python:3.11-slim
WORKDIR /app
ENV USE_TF=0 HF_HOME=/app/models PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Download the model now, so the server starts without internet access to Hugging Face.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
ENV HF_HUB_OFFLINE=1

COPY backend/ ./backend/
COPY --from=frontend /app/frontend/dist ./frontend/dist

# Do not run as root.
RUN useradd --no-create-home appuser && chown -R appuser /app/models
USER appuser

EXPOSE 8000
CMD ["sh", "-c", "uvicorn api:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8000}"]
