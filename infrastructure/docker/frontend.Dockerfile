# AgentCloud Streamlit frontend. Build context: repo root.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app
COPY apps/frontend/requirements.txt apps/frontend/requirements.txt
RUN pip install -r apps/frontend/requirements.txt

COPY apps/frontend apps/frontend

RUN useradd --uid 10001 --user-group --create-home --shell /usr/sbin/nologin agentcloud
USER 10001:10001
WORKDIR /app/apps/frontend

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"

CMD ["streamlit", "run", "streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
