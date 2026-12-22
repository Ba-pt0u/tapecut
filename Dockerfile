FROM python:3.12-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
 && if [ "$(dpkg --print-architecture)" = amd64 ]; then apt-get install -y --no-install-recommends i965-va-driver intel-media-va-driver; fi \
 && rm -rf /var/lib/apt/lists/*
# rapidocr pulls the GUI build of OpenCV, which needs libGL: swap in the headless one
RUN pip install --no-cache-dir rapidocr-onnxruntime \
 && pip uninstall -y opencv-python \
 && pip install --no-cache-dir opencv-python-headless
WORKDIR /app
COPY tapecut tapecut
ENV TAPECUT_DATA=/data PYTHONUNBUFFERED=1
ENTRYPOINT ["python", "-m", "tapecut"]
