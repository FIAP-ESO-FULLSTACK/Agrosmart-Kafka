FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

# Usa o Python 3.13 que ja vem na imagem (nao baixa outro)
ENV UV_PYTHON_DOWNLOADS=0
WORKDIR /app

# 1) So as dependencias (camada em cache: muda pouco)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# 2) O codigo do projeto
COPY README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev

# O comando "agrosmart" fica no .venv
ENV PATH="/app/.venv/bin:$PATH"
CMD ["agrosmart"]
