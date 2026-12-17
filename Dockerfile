FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY scheduler.py experiment.py ./
USER 65532:65532
ENTRYPOINT ["python", "scheduler.py"]
