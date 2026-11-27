# Local Linux/AMD64 release qualification. See QUALIFICATION.md for input preparation.
FROM alpine@sha256:644c1ad8fc45cc581ab1b5ea7ec1bebc9b037fd4801ad697ca124deb3f9c9332 AS packages
COPY alpine-amd64.sha256 /locks/apks
RUN --network=none --mount=type=bind,from=apks,target=/apks \
    cd /apks && sha256sum -c /locks/apks && \
    awk '{print "/apks/" $2}' /locks/apks | xargs apk --repositories-file /dev/null --no-network add

FROM packages AS app
ARG APP_TAR_SHA256
RUN --network=none --mount=type=bind,from=payload,target=/input \
    echo "${APP_TAR_SHA256}  /input/app.tar" | sha256sum -c - && \
    mkdir /bundle && tar -xf /input/app.tar -C /bundle && \
    printf 'nonroot:x:65532:65532:DocRAG:/nonexistent:/sbin/nologin\n' > /bundle/passwd && \
    printf 'nonroot:x:65532:\n' > /bundle/group && \
    mkdir -p /runtime-fs/tmp && chmod 1777 /runtime-fs/tmp

FROM scratch
ARG SOURCE_COMMIT
ARG APP_TAR_SHA256
LABEL org.opencontainers.image.revision=$SOURCE_COMMIT io.docrag.bundle.sha256=$APP_TAR_SHA256
COPY --from=packages /usr/bin/node /usr/bin/node
COPY --from=packages /lib/ld-musl-x86_64.so.1 /lib/ld-musl-x86_64.so.1
COPY --from=packages /lib/libc.musl-x86_64.so.1 /lib/libc.musl-x86_64.so.1
COPY --from=packages /usr/lib /usr/lib
COPY --from=packages /usr/share/icu /usr/share/icu
COPY --from=packages /etc/ssl /etc/ssl
COPY --from=packages /usr/share/ca-certificates /usr/share/ca-certificates
COPY --from=packages /etc/alpine-release /etc/alpine-release
COPY --from=packages /etc/os-release /etc/os-release
# Retain the full builder package inventory so scanners can attribute copied libraries.
COPY --from=packages /lib/apk/db/installed /lib/apk/db/installed
COPY --from=app /bundle/passwd /etc/passwd
COPY --from=app /bundle/group /etc/group
COPY --from=app /runtime-fs/ /
WORKDIR /app
COPY --from=app /bundle/.next/standalone ./
COPY --from=app /bundle/.next/static ./.next/static
COPY --from=app /bundle/public ./public
COPY --from=app --chown=65532:65532 /bundle/runtime-cache ./.next/cache
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000 RERANKER_ENABLED=false
USER 65532:65532
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=6 CMD ["/usr/bin/node","-e","fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"]
ENTRYPOINT ["/usr/bin/node"]
CMD ["server.js"]
