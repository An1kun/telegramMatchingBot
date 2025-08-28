FROM python:3.13-slim

WORKDIR /bot

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

COPY pyproject.toml .
COPY poetry.lock .

RUN apt-get update

# Install Poetry
RUN apt-get install -y --no-install-recommends curl \
    && curl -sSL https://install.python-poetry.org | POETRY_VERSION=2.0.1 python3 -
ENV PATH="/root/.local/bin:$PATH"

# Install dependencies
RUN apt-get install -y --no-install-recommends gcc \
    && poetry install \
    && apt-get remove -y gcc

COPY . .

# Convert DOS line endings to Unix
RUN apt-get install -y --no-install-recommends dos2unix \
    && dos2unix ./scripts/*.sh \
    && apt-get remove -y dos2unix

# Expose debugpy port for debugging
EXPOSE 5678

# Production
# CMD ["/root/.local/bin/poetry", "run", "python3", "./GeniusXBot/bot.py"]
CMD poetry run bash ./scripts/compile-translations.sh && \
    poetry run python3 ./GeniusXBot/bot.py

# Development
# CMD ["/root/.local/bin/poetry", "run", "python3", "-m", "debugpy", "--listen", "0.0.0.0:5678", "--wait-for-client", "./GeniusXBot/bot.py"]
