FROM python:3.12-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
 && if [ "$(dpkg --print-architecture)" = amd64 ]; then apt-get install -y --no-install-recommends i965-va-driver intel-media-va-driver; fi \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY tapecut tapecut
ENV TAPECUT_DATA=/data PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "-m", "tapecut"]
