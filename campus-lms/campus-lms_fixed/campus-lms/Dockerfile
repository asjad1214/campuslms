FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app

# Run as an unprivileged user
RUN useradd --create-home --uid 10001 lms \
    && chown -R lms:lms /app
USER lms

EXPOSE 5000
CMD ["python", "run.py"]
