FROM python:3.12-slim-bookworm AS converter
RUN apt-get update && apt-get install -y --no-install-recommends build-essential autoconf automake libtool curl ca-certificates xz-utils pkg-config libpcre2-dev zlib1g-dev texinfo help2man && rm -rf /var/lib/apt/lists/*
WORKDIR /build
# Use the official release archive and verify its published SHA256.
RUN set -eux; \
    for url in \
      https://mirrors.kernel.org/gnu/libredwg/libredwg-0.15.tar.xz \
      https://ftp.gnu.org/gnu/libredwg/libredwg-0.15.tar.xz \
      https://ftp.task.gda.pl/mirror/ftp.gnu.org/gnu/libredwg/libredwg-0.15.tar.xz \
      https://github.com/LibreDWG/libredwg/releases/download/0.15/libredwg-0.15.tar.xz; do \
      if curl -fL --connect-timeout 15 --max-time 120 --retry 2 "$url" -o libredwg.tar.xz && \
         echo 'fa24ad4798fcb68ac3432bc6658f037a58d094bde764fa2ca32d86a25266b48d  libredwg.tar.xz' | sha256sum -c -; then \
         touch /build/download-ok; break; \
      fi; \
    done; \
    test -f /build/download-ok
RUN tar -xJf libredwg.tar.xz
WORKDIR /build/libredwg-0.15
RUN ./configure --prefix=/usr/local --disable-bindings --disable-docs --disable-static CFLAGS='-O1 -g0' || (tail -n 100 config.log; exit 1)
RUN make -j1
RUN make install DESTDIR=/stage

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PORT=10000 DJANGO_DEBUG=0
RUN apt-get update && apt-get install -y --no-install-recommends libpcre2-8-0 zlib1g libstdc++6 && rm -rf /var/lib/apt/lists/*
COPY --from=converter /stage/usr/local/ /usr/local/
RUN ldconfig && dwg2dxf --version && dxf2dwg --version
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . /upload/
RUN python /upload/restore_project.py /app
RUN python manage.py collectstatic --noinput && python scripts/host_examples.py && useradd --create-home --uid 10001 plancheck
USER plancheck
EXPOSE 10000
CMD ["sh", "-c", "exec gunicorn backend.config.wsgi:application --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 1 --timeout 90 --access-logfile - --error-logfile -"]
