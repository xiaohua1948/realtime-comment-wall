# 阶段一：构建 Vue 3 前端
FROM node:22-alpine AS web-builder

WORKDIR /web
COPY web/package*.json ./
RUN npm install
COPY web/ ./
RUN npm run build

# 阶段二：Python 运行时
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY api/requirements.txt ./api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt

COPY api/ ./api/
COPY --from=web-builder /web/dist ./web/dist

RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uvicorn", "api.main:application", "--host", "0.0.0.0", "--port", "8000"]
