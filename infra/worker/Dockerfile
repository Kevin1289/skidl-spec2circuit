# Worker image: ngspice + Python + the spec2circuit harness.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends ngspice \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md ./
COPY spec2circuit ./spec2circuit
RUN pip install --no-cache-dir -e ".[build,dev]"
COPY . .

CMD ["spec2circuit", "--help"]
