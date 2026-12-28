FROM python:3.15.3-slim

WORKDIR /app_root

# Every package comes ready to use for 64-bit systems, so no compiler is needed
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Set PYTHONPATH so app package is importable
ENV PYTHONPATH=/app_root

# Ensure data directory exists for SQLite
RUN mkdir -p /app_root/app/data /app_root/app/static/images/products /app_root/app/static/images/cards

EXPOSE 80 443

CMD ["python", "app/run.py"]
