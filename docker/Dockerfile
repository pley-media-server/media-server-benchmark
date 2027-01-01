# The load generator: it makes the test media, plays the client to every
# server, and measures. It has no part in what the servers do.

FROM alpine:3.23 AS vmaf
RUN apk add --no-cache build-base meson nasm ninja xxd
ARG VMAF=3.0.0
ADD https://github.com/Netflix/vmaf/archive/refs/tags/v${VMAF}.tar.gz /vmaf.tar.gz
RUN tar xzf /vmaf.tar.gz && cd vmaf-${VMAF}/libvmaf \
 && meson setup build --buildtype release --default-library static -Denable_tests=false -Denable_docs=false \
 && ninja -C build && install -s build/tools/vmaf /usr/local/bin/vmaf

FROM python:3.13-alpine
RUN apk add --no-cache ffmpeg font-dejavu mkvtoolnix wrk
COPY --from=vmaf /usr/local/bin/vmaf /usr/local/bin/vmaf
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY msbench /app/msbench
COPY adapters /app/adapters
WORKDIR /app
CMD ["sleep", "infinity"]
