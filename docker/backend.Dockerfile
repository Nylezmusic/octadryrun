FROM python:3.11-slim
ARG WITH_EMERGENT=false
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/octa
COPY backend/requirements-portable.txt backend/requirements-portable.txt
RUN pip install --no-cache-dir -r backend/requirements-portable.txt \
 && if [ "$WITH_EMERGENT" = "true" ]; then pip install --no-cache-dir emergentintegrations --extra-index-url https://d33sy5i8bnduwe.cloudfront.net/simple/; fi
COPY backend backend
COPY native native
COPY scripts scripts
COPY VERSION VERSION
RUN rm -f backend/.env && useradd -r -u 1001 octa && chown -R octa /opt/octa
USER octa
WORKDIR /opt/octa/backend
EXPOSE 8001
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001"]
