FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY marketing_os marketing_os
RUN useradd -m -u 10001 app && mkdir /data && chown app /data
USER app
ENV MARKETING_DATA_DIR=/data
CMD ["uvicorn","marketing_os.api:app","--host","0.0.0.0","--port","8000"]
