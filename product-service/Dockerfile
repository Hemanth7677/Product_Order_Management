FROM python:3.12-slim
WORKDIR /code
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini .
COPY migrations ./migrations
COPY product_app ./product_app
EXPOSE 8000
CMD ["uvicorn", "product_app.main:app", "--host", "0.0.0.0", "--port", "8000"]
