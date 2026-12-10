FROM python:3.11-slim

LABEL org.opencontainers.image.source="https://github.com/tair-opensource/resp-compatibility"
LABEL org.opencontainers.image.description="Automated RESP2/RESP3 compatibility test suite for Valkey, Redis, and RESP-compatible databases"
LABEL org.opencontainers.image.licenses="Apache-2.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY cts.json resp_compatibility.py /app/
COPY resp_compat /app/resp_compat

ENTRYPOINT ["python3", "/app/resp_compatibility.py"]
CMD ["--help"]
