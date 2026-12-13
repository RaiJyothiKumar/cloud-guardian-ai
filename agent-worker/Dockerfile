FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app:/app/services"

WORKDIR /app

RUN groupadd -r cgworker && useradd -r -g cgworker -u 10001 -m cgworker

COPY agent-worker/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY services/shared /app/shared
COPY services/safety_floor.py /app/safety_floor.py
COPY services/rbac_utils.py /app/services/rbac_utils.py
COPY services/approvals_service_lambda /app/services/approvals_service_lambda
COPY agent-worker /app

RUN chown -R cgworker:cgworker /app

USER cgworker

CMD ["python", "worker.py"]
