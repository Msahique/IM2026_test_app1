FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

EXPOSE 7001

# SS1_URL can be overridden at runtime:
#   docker run -e SS1_URL=http://ss1-host:8000 ...
ENV SS1_URL=http://localhost:8000

CMD ["python", "main.py"]
