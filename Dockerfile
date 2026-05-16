FROM python:3.12-slim

WORKDIR /app

# Копіюємо та встановлюємо залежності
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо весь код проєкту
COPY . .

# Cloud Run очікує, що додаток слухатиме порт 8080
EXPOSE 8080

# Запуск FastAPI додатка через uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
