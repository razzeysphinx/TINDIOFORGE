FROM python:3.12-slim
WORKDIR /app
COPY *.py dashboard.html dashboard.js ./
RUN useradd --create-home forge && mkdir /data && chown forge:forge /data
USER forge
CMD ["python","forge_web.py","--db","/data/forge.db"]
