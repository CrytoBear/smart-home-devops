FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# Copied first so this layer is reused when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run as a normal user; /data is where the SQLite file is kept
RUN useradd --no-create-home appuser && mkdir /data && chown appuser /data
USER appuser

EXPOSE 8000

# One worker, because the worker also holds the single MQTT connection
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "wsgi:app"]
