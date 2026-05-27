FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 預設環境變數（可被 docker-compose 覆蓋）
ENV NODE_ID=Node-Alpha
ENV NODE_PORT=5001
ENV AUTHORITIES=Node-Alpha,Node-Beta,Node-Gamma
ENV AUTO_MINE=true
ENV MINE_INTERVAL=15

EXPOSE ${NODE_PORT}

CMD ["python", "app.py"]
