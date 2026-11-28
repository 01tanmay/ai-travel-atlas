FROM node:22-alpine AS ui
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY --from=ui /app/frontend/dist ./frontend/dist
RUN mkdir -p /app/data/maps && useradd --uid 10001 --create-home atlas && chown -R atlas:atlas /app/data
USER atlas
ENV ATLAS_DB=/app/data/atlas.sqlite ATLAS_MEDIA=/app/data/media
EXPOSE 8000
CMD ["sh","-c","test -n \"$ATLAS_USERNAME\" && test -n \"$ATLAS_PASSWORD\" || { echo 'Set private workspace credentials'; exit 1; }; exec python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"]
