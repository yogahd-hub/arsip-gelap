# Server model AnimatedDrawings (deteksi tokoh + pose), versi paket sama dengan Dockerfile asli,
# tapi di atas image Python 3.8 resmi (image conda asli sudah tidak bisa di-build).
FROM python:3.8-slim-bookworm
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install --no-install-recommends -y \
      ca-certificates curl wget git gcc g++ build-essential default-jre-headless libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir openmim \
 && pip install --no-cache-dir torch==2.0.0+cpu torchvision==0.15.1+cpu --index-url https://download.pytorch.org/whl/cpu \
 && mim install mmcv-full==1.7.0 \
 && pip install --no-cache-dir mmdet==2.27.0 torchserve==0.7.1
RUN git clone https://github.com/jin-s13/xtcocoapi.git /xtcocoapi && cd /xtcocoapi \
 && pip install --no-cache-dir -r requirements.txt && python setup.py install
RUN pip install --no-cache-dir mmpose==0.29.0 numpy==1.24.4
RUN mkdir -p /home/torchserve/model-store \
 && wget -q https://github.com/facebookresearch/AnimatedDrawings/releases/download/v0.0.1/drawn_humanoid_detector.mar -P /home/torchserve/model-store/ \
 && wget -q https://github.com/facebookresearch/AnimatedDrawings/releases/download/v0.0.1/drawn_humanoid_pose_estimator.mar -P /home/torchserve/model-store/
COPY config.properties /home/torchserve/config.properties
CMD torchserve --start --ts-config /home/torchserve/config.properties && sleep infinity
