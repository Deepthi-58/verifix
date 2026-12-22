# The sandbox image: a small Linux with Python 3.11 and pytest, nothing else.
# VeriFix runs every test command inside a container made from this image,
# so code written by the model never runs directly on your computer.
FROM python:3.11-slim

RUN pip install --no-cache-dir "pytest>=8"

# Never write .pyc files or pytest caches: the project folder is mounted read-only.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Run as a normal user, not root, inside the container.
RUN useradd --create-home runner
USER runner
WORKDIR /work
