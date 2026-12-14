FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt pyproject.toml README.md ./
RUN pip install -r requirements.txt
COPY src ./src
COPY config ./config
COPY datasets/sample_flows.csv datasets/feature_schema.json ./datasets/
RUN pip install -e . --no-deps
# Data, models and results are mounted as volumes (see docker-compose.yml).
ENTRYPOINT ["python", "-m", "nids"]
CMD ["--help"]
