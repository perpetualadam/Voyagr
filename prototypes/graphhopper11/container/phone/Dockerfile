FROM eclipse-temurin@sha256:7a0b2bc7e1372bb05ee361fb79e8a9e822df47343b8716253b3bbaa75060653e AS jdk
FROM python@sha256:a83ba18aef0f865b1a4a611c2cf460fe446f2795673bbb9fe43be570439e3b39
COPY --from=jdk /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk PATH=/opt/java/openjdk/bin:$PATH PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHON_DOTENV_DISABLED=1 VOYAGR_PERSONAL_MODE=1
COPY requirements.lock /build/requirements.lock
COPY wheels/ /build/wheels/
RUN python -m pip install --no-index --find-links=/build/wheels --require-hashes -r /build/requirements.lock
COPY app/ /app/
RUN find /app -type d -exec chmod 0555 {} + && find /app -type f -exec chmod 0444 {} +
WORKDIR /state
USER 10001:10001
ENTRYPOINT ["gunicorn", "--chdir=/state", "--workers=1", "--threads=1", "--bind=unix:/run/gh11/service.sock", "--umask=0077", "--timeout=120", "--graceful-timeout=10", "--worker-tmp-dir=/tmp", "--access-logfile=/dev/null", "--error-logfile=-", "prototypes.graphhopper11.container.phone.wsgi:app"]
