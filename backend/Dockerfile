FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY packages/plugin-sdk /tmp/plugin-sdk
COPY plugins/official/metadata-tools /tmp/metadata-tools
COPY backend/pyproject.toml .
COPY backend/constraints-ci.txt ./constraints-ci.txt
COPY backend/app ./app
COPY backend/alembic.ini .
COPY backend/migrations ./migrations
COPY backend/scripts ./scripts
RUN pip install --no-cache-dir -c constraints-ci.txt /tmp/plugin-sdk /tmp/metadata-tools . && useradd --create-home --uid 10001 appuser && mkdir -p /run/javarchive && chown 10001:10001 /run/javarchive
USER appuser
EXPOSE 8000
# Avoid logging private request paths and query strings by default.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
