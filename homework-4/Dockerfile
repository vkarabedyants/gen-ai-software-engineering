FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: run the offline pipeline check (verify agents/skills/artifacts + tests).
CMD ["python", "run_pipeline.py", "--check"]
