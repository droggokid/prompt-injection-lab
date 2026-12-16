FROM python:3.13.3-slim

RUN python -m pip install --no-cache-dir prompt-toolkit==3.0.52 wcwidth==0.2.13
