FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 make \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /work
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock* README.md ./
COPY src ./src
RUN uv sync --extra dev --extra app
COPY . .
EXPOSE 8501
CMD ["uv", "run", "streamlit", "run", "app/main.py", "--server.address=0.0.0.0"]
