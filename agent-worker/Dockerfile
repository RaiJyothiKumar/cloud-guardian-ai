FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app"

WORKDIR /app

RUN groupadd -r cgworker && useradd -r -g cgworker -u 10001 -m cgworker

COPY agent-worker/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY services/shared /app/shared
COPY services/safety_floor.py /app/safety_floor.py
COPY agent-worker /app

RUN chown -R cgworker:cgworker /app

USER cgworker

CMD ["python", "-m", "pytest", "tests/test_anomaly_detector.py", "-v"]
