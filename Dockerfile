# Backend: API + env + training
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY run_demo_api.py .
COPY demo/ ./demo/

ENV PYTHONPATH=/app
EXPOSE 8000 8001

# Default: run mock API (override in compose for train/demo)
CMD ["python", "-m", "uvicorn", "backend.api.app:app", "--host", "0.0.0.0", "--port", "8001"]
