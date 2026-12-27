FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY data ./data
COPY webapp ./webapp
EXPOSE 8080
RUN mkdir -p /app/storage
CMD ["python", "-m", "app.main"]
