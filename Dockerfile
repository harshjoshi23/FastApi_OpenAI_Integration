FROM python:3.12-slim
WORKDIR /app
COPY App/requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home appuser
COPY App/ App/
USER appuser
ENV PORT=8080 PYTHONUNBUFFERED=1
CMD ["sh", "-c", "exec uvicorn App.main:app --host 0.0.0.0 --port \"$PORT\""]
