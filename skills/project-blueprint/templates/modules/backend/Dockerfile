# Backend: ONE Dockerfile for local and server. There is no server.Dockerfile because the image is the same;
# only the run command differs. The default CMD is the server start. The dev compose overrides it:
#   command: uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload   (+ bind mount ./Backend:/app)
# Replace base image, install and CMD for your stack.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .
EXPOSE 5000

# Server default (no reload).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "5000"]
