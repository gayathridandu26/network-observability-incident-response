FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 lab && mkdir -p /app/output && chown lab:lab /app/output
COPY --chown=lab:lab . .
USER lab
ENV LAB_DB=/app/output/service.db PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready',timeout=3)"
CMD ["uvicorn","service:app","--host","0.0.0.0","--port","8000","--no-access-log"]
