FROM python:3.12-slim
RUN useradd -m -u 1000 user
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt
USER user
WORKDIR /home/user/app
COPY --chown=user . .
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
