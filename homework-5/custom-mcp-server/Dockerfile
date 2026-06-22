# Reproducible build + test for the custom FastMCP server (Homework 5, Task 4).
#   docker build -t hw5-mcp . && docker run --rm hw5-mcp
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: run the test suite (unit + integration). Override CMD to run the
# server itself:  docker run --rm hw5-mcp python server.py
CMD ["python", "-m", "pytest", "-q"]
