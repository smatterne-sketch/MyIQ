FROM python:3.13-alpine
RUN apk add --no-cache tzdata
ENV TZ=Europe/Brussels \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    MYIQ_DB=/data/myiq.db MYIQ_HOST=0.0.0.0 MYIQ_PORT=8090 MYIQ_TAILSCALE_VERPLICHT=1
WORKDIR /app
COPY iqmeter ./iqmeter
COPY web ./web
COPY data/vragen ./data/vragen
USER 1000
EXPOSE 8090
HEALTHCHECK --interval=60s --timeout=5s CMD wget -qO- http://127.0.0.1:8090/gezond || exit 1
CMD ["python3", "-m", "iqmeter.server"]
