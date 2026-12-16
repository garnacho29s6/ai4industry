# syntax=docker/dockerfile:1
FROM python:3.13-slim
WORKDIR /app/runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY runtime/requirements.txt /tmp/core-requirements.txt
COPY image_app/requirements-image.txt /tmp/image-requirements.txt
RUN pip install --no-cache-dir torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cu130 \
 && pip install --no-cache-dir -r /tmp/core-requirements.txt sentencepiece==0.2.3 einops==0.8.2 peft==0.20.0 -r /tmp/image-requirements.txt \
 && pip check
COPY runtime/ /app/runtime/
COPY overlay/ /app/overlay/
COPY epoch_2/ /app/epoch_2/
COPY image_app/ /app/image_app/
ENV OMP_THREAD_LIMIT=2 PYTHONPATH=/app/runtime:/app/overlay:/app/image_app HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false AI4I_ADAPTER=/app/epoch_2
# Build verifies resources without GPU or internet; GPU smoke follows deployment.
RUN --network=none python /app/runtime/verify_assets.py && python /app/image_app/audit_budget.py --models /app/runtime/models --adapter /app/epoch_2 --runtime /app/runtime --out /app/parameter_budget.json
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=300s --retries=5 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=3).read()"
CMD ["python", "-m", "uvicorn", "service:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
