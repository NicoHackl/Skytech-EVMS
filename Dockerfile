FROM python:3.11-slim

WORKDIR /app

# libpq5 für psycopg (Data Insight).
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ .

EXPOSE 8099
CMD ["python3", "main.py"]
