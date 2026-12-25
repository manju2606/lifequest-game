# LifeQuest game API. Build context is the repository root so the content packs are included.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv/apps/game-api
COPY apps/game-api/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY apps/game-api/ ./
COPY content/ /srv/content/
RUN useradd --create-home --uid 10001 lq && chown -R lq /srv
USER lq

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4).status == 200 else 1)"
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
