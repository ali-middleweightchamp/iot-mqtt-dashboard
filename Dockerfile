FROM iot-base:latest
WORKDIR /app
COPY *.py ./
EXPOSE 5000
CMD ["python", "app.py"]
