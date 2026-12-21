FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=8080
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m savingwise && chown savingwise /app
COPY *.py ./
COPY public public
COPY templates templates
USER savingwise
EXPOSE 8080
CMD ["python", "main.py"]
