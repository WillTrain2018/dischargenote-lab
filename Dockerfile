FROM python:3.13-slim
WORKDIR /srv

# Packages first: this layer is reused until requirements-app.txt changes.
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt

# Only what the app needs. No tests, notebooks, golden sets or .env.
COPY settings.toml .
COPY app/ app/
COPY data/guidelines.jsonl data/

# Don't run as root.
RUN useradd --create-home runner && mkdir .eval_cache && chown runner .eval_cache
USER runner

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "8000"]
