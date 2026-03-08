# Backend: API + env + training
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY demo/ ./demo/
COPY run_demo_api.py .
COPY app.py .

ENV PYTHONPATH=/app
EXPOSE 7860

# Hugging Face Spaces requires port 7860
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
