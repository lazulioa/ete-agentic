FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
COPY finetune ./finetune
RUN pip install --no-cache-dir -e .
CMD ["python", "-c", "import ete_agentic; print('ete-agentic', ete_agentic.__version__)"]
