# Reproducible build + test for the banking pipeline (Homework 6).
#   docker build -t hw6 . && docker run --rm hw6
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: run the full test suite. Override to run the pipeline:
#   docker run --rm hw6 python integrator.py
CMD ["python", "-m", "pytest", "-q"]
