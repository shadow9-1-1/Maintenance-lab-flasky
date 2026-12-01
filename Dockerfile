FROM python:3.13-slim

ENV FLASK_APP=flasky.py
ENV FLASK_CONFIG=docker

RUN useradd --create-home flasky
USER flasky

WORKDIR /home/flasky

COPY requirements requirements
RUN python -m venv venv
RUN venv/bin/pip install --no-cache-dir -r requirements/demo.txt

COPY app app
COPY migrations migrations
COPY flasky.py config.py boot.sh ./

# run-time configuration
EXPOSE 5000
ENTRYPOINT ["/bin/sh", "./boot.sh"]
