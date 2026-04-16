FROM python:3.11-slim

WORKDIR /app

# Install dependencies using pip instead of uv
COPY pyproject.toml ./
RUN pip install --no-cache-dir -e .

COPY . .

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
