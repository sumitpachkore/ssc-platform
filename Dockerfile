FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY web web
# run as an ordinary user, not root
RUN useradd --create-home --uid 10001 app && mkdir -p /data && chown app /data
USER app
ENV DATA_DIR=/data
VOLUME /data
EXPOSE 8000
# Hosts like Render set $PORT; fall back to 8000 for local Docker
CMD ["sh","-c","exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
