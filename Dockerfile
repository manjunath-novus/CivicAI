FROM python:3.14-slim-trixie AS dependencies

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

COPY backend/requirements.txt ./requirements.txt

# Install CPU-only PyTorch
RUN python -m pip install \
    --no-cache-dir \
    --timeout 120 \
    --retries 5 \
    "torch==2.16.0+cpu" \
    --index-url https://download.pytorch.org/whl/cpu

# Install remaining application dependencies
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install \
    --timeout 120 \
    --retries 10 \
    --resume-retries 20 \
    -r requirements.txt

RUN python -m pip install \
    --no-cache-dir \
    --upgrade \
    "setuptools==84.2.1"

# Verify CPU-only PyTorch
RUN python -c "import torch; assert torch.version.cuda is None; print('CPU-only PyTorch:', torch.__version__)"

# ==========================================
# Runtime stage
# ==========================================

FROM python:3.14-slim-trixie AS runtime

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

RUN python -m pip install \
    --no-cache-dir \
    --upgrade \
    "setuptools==84.2.1"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid 10001 civicai \
    && useradd \
        --uid 10001 \
        --gid 10001 \
        --create-home \
        --shell /usr/sbin/nologin \
        civicai \
    && mkdir -p \
        /app/storage/complaint_attachments \
    && chown -R civicai:civicai /app

COPY --from=dependencies \
    /opt/venv \
    /opt/venv

RUN /usr/local/bin/python -m pip install \
    --no-cache-dir \
    --upgrade \
    "setuptools==84.2.1" \
    && /opt/venv/bin/python -m pip install \
    --no-cache-dir \
    --upgrade \
    "setuptools==84.2.1"

COPY --chown=civicai:civicai \
    backend \
    ./backend

COPY --chown=civicai:civicai \
    alembic.ini \
    ./alembic.ini

USER civicai

EXPOSE 8000

CMD ["python", "-m", "uvicorn", \
     "backend.app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "1"]