FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check
COPY fieldtest/ ./fieldtest/
RUN chmod -R a+rX /app/fieldtest && mkdir /data && chown 10001:10001 /data && chmod 0700 /data
USER 10001:10001
CMD ["python", "-m", "fieldtest.bot"]
