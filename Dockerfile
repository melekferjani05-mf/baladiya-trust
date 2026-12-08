FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libpq-dev \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

RUN python -c "from solcx import install_solc; install_solc('0.8.20')"

COPY . .

EXPOSE 8000 8501 50051

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali
