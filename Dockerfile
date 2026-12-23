# Container for the platform, so it can run on any host chosen in Step 4
# (for example Google Cloud Run behind Google sign-in).
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV AUTH_MODE=proxy PORT=8080 SHOW_EXAMPLES=0
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
