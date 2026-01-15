FROM python:3.12-slim AS builder
WORKDIR /app
COPY pyproject.toml README.md LICENSE /app/
COPY src /app/src
COPY examples /app/examples
RUN pip install --upgrade pip && pip wheel --no-cache-dir --no-deps -w /wheels .

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    USER=app \
    UID=10001 \
    GID=10001
RUN addgroup --system --gid ${GID} ${USER} && \
    adduser --system --uid ${UID} --ingroup ${USER} ${USER}
WORKDIR /app
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && pip install --no-cache-dir uvicorn
COPY src/mlflowx/server/static /app/src/mlflowx/server/static
USER ${USER}
EXPOSE 8000
CMD ["python", "-m", "mlflowx.cli.main", "server", "--host", "0.0.0.0", "--port", "8000"]

