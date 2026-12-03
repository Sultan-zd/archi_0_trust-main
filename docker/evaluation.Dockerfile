# Image de l'evaluation chiffree : le code de l'API et de l'IA, plus matplotlib pour les graphiques.
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY docker/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt matplotlib
COPY ai ./ai
COPY api ./api
COPY models ./models
COPY data/processed/demo_flows.json ./data/processed/demo_flows.json
COPY evaluation ./evaluation
CMD ["python", "-m", "evaluation.run_evaluation"]
