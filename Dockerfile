FROM python:3.12-slim
WORKDIR /app
COPY *.py dashboard.html dashboard.js motion_lab.html motion_lab.js forge_site_motion.js framework_react_LICENSE.txt framework_vue_LICENSE.txt framework_tailwind_LICENSE.txt framework_next_LICENSE.txt framework_esbuild_LICENSE.txt ./
COPY docs/research/upstream-pins.json ./docs/research/upstream-pins.json
RUN useradd --create-home forge && mkdir /data && chown forge:forge /data
USER forge
CMD ["python","forge_web.py","--db","/data/forge.db"]
