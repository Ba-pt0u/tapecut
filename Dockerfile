FROM python:3.12-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libglib2.0-0t64 \
 && if [ "$(dpkg --print-architecture)" = amd64 ]; then apt-get install -y --no-install-recommends i965-va-driver intel-media-va-driver; fi \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md ./
COPY tapecut tapecut
# the OCR package pulls the desktop build of OpenCV, which needs a display: swap it
RUN pip install --no-cache-dir ".[ocr]" \
 && pip uninstall -y opencv-python \
 && pip install --no-cache-dir --force-reinstall --no-deps opencv-python-headless
COPY docker/entrypoint.sh /entrypoint.sh
ENV TAPECUT_DATA=/data TAPECUT_ROOTS=/videos:/output PYTHONUNBUFFERED=1
VOLUME ["/data"]
EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8000", "--no-browser"]
