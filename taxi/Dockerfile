FROM python:3.14-slim
# Leise Git-Warnungen von MLflow abschalten, keine Nutzungsdaten an MLflow senden, Ausgaben sofort zeigen
ENV GIT_PYTHON_REFRESH=quiet MLFLOW_DISABLE_TELEMETRY=true PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY fahrtdauer/ fahrtdauer/
CMD ["python", "-m", "fahrtdauer.pipeline"]
