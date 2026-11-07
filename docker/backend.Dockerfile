FROM python:3.11-slim
WORKDIR /app/backend
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt --extra-index-url https://d33sy5i8bnduwe.cloudfront.net/simple/
COPY . .
COPY ../native /app/native
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001"]
