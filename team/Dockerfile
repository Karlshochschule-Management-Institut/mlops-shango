FROM python:3.14-slim
# Ab Tag 6: leise Git-Warnungen von MLflow, keine Nutzungsdaten an MLflow, Ausgaben sofort zeigen
ENV GIT_PYTHON_REFRESH=quiet MLFLOW_DISABLE_TELEMETRY=true PYTHONUNBUFFERED=1

# Pakete installieren (als root)
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# JupyterLab läuft als normaler Benutzer, nicht als root
RUN useradd --create-home kurs
USER kurs
WORKDIR /work

EXPOSE 8888
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser"]
