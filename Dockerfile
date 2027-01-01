FROM node:22-bookworm-slim AS frontend-build

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

RUN npm test && npm run build


FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY backend/requirements.txt ./backend/requirements.txt

RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ ./backend/

COPY scripts/__init__.py scripts/db.py scripts/model.py ./scripts/

COPY --from=frontend-build /frontend/dist ./frontend/dist

EXPOSE 10000

CMD ["sh", "-c", "exec uvicorn backend.web:app --host 0.0.0.0 --port ${PORT:-10000}"]
