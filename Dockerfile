# Mawid container image (Sprint 3 - DevOps). Build:  docker build -t mawid .
# Run:  docker run -p 8000:8000 -e MAWID_SECRET_KEY=change-me -v mawid-data:/data mawid
FROM public.ecr.aws/docker/library/python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY mawid ./mawid
COPY wsgi.py .

ENV MAWID_DB=/data/mawid.sqlite \
    MAWID_SPRINT=3 \
    PYTHONUNBUFFERED=1
RUN mkdir -p /data && useradd --create-home mawid && chown -R mawid /data
USER mawid
VOLUME ["/data"]
EXPOSE 8000
CMD ["gunicorn", "--workers", "2", "--bind", "0.0.0.0:8000", "wsgi:app"]
