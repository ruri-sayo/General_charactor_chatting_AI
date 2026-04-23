FROM python:3.12-slim

WORKDIR /app

COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/src/ ./src/
COPY Character.md ./Character.md

ENV PYTHONUNBUFFERED=1

CMD ["python", "src/main.py"]
