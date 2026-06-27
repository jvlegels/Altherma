FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY app ./app
RUN pip install --no-cache-dir .
EXPOSE 8000
ENV ALTHERMA_BIND_HOST=0.0.0.0 ALTHERMA_SOURCE=simulator
CMD ["python", "-m", "altherma_monitor"]
