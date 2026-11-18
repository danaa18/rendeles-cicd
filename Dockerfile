# Az alkalmazás futtatható artifactja: konténer image.
FROM python:3.12-slim

# A pipeline adja át a git commit azonosítót, így a futó példányról
# (/health) mindig látszik, melyik build fut.
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    DB_PATH=/data/orders.db \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY wsgi.py .

# Nem root felhasználóval futtatjuk (biztonsági jó gyakorlat).
RUN useradd --system --uid 10001 appuser \
    && mkdir -p /data && chown appuser /data
USER appuser

EXPOSE 5000
VOLUME ["/data"]

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health')"

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "wsgi:app"]
