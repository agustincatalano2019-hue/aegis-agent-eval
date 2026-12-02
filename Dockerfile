FROM python:3.12-slim
WORKDIR /app
COPY aegis aegis
COPY tests tests
RUN python -m unittest discover -s tests
ENTRYPOINT ["python","-m","aegis.benchmark"]
