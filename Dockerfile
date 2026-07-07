FROM python:3.12-slim
RUN pip install --no-cache-dir bolsai-mcp
ENTRYPOINT ["bolsai-mcp"]
