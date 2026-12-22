FROM ghcr.io/astral-sh/uv:0.12.23 AS uv

FROM python:3.12.14-slim-bookworm AS build-base
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
COPY src ./src

# Existing frozen online build, retained as the default target.
FROM build-base AS build
RUN uv sync --frozen --no-dev --no-editable --python /usr/local/bin/python

# Explicit offline target: verified wheels are an external read-only build input.
FROM build-base AS build-offline
RUN --mount=type=bind,from=verified_wheels,target=/verified,readonly <<'SH'
set -eu
python - <<'PY'
from pathlib import Path
import tomllib
import zipfile
from email.parser import Parser
project = tomllib.loads(Path('pyproject.toml').read_text())['project']
wheels = list(Path('/verified').glob('eazy_backend-*.whl'))
assert len(wheels) == 1
with zipfile.ZipFile(wheels[0]) as wheel:
    expected = {p.relative_to('src').as_posix(): p for p in Path('src').rglob('*') if p.is_file()}
    packaged = {n for n in wheel.namelist() if n.startswith('eazy/') and not n.endswith('/')}
    assert packaged == set(expected)
    assert all(wheel.read(n) == p.read_bytes() for n, p in expected.items())
    metadata = [n for n in wheel.namelist() if n.endswith('.dist-info/METADATA')]
    assert len(metadata) == 1
    info = Parser().parsestr(wheel.read(metadata[0]).decode())
    assert info['Name'].replace('_', '-') == project['name']
    assert info['Version'] == project['version']
    prefix = metadata[0].rsplit('/', 1)[0] + '/'
    assert all(n.startswith(('eazy/', prefix)) for n in wheel.namelist())
    assert not any(n.endswith(('.pth', 'entry_points.txt')) for n in wheel.namelist())
print('Verified application wheel matches current build-context source')
PY
uv export --frozen --offline --no-dev --no-emit-project --no-annotate --no-header --output-file=/tmp/runtime.lock --quiet
uv venv --python=/usr/local/bin/python /app/.venv
uv pip install --python=/app/.venv/bin/python --offline --no-index --find-links=/verified --require-hashes --no-deps --requirement=/tmp/runtime.lock
uv pip install --python=/app/.venv/bin/python --offline --no-index --find-links=/verified --require-hashes --no-deps --requirement=/verified/app.lock
uv pip check --python=/app/.venv/bin/python
SH

FROM python:3.12.14-slim-bookworm AS runtime-base
ENV PATH="/app/.venv/bin:$PATH" \
    EAZY_ENV=staging \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
USER 65532:65532
EXPOSE 8080
CMD ["python", "-m", "eazy.staging_runtime"]

FROM runtime-base AS offline
COPY --from=build-offline /app/.venv /app/.venv

FROM runtime-base AS runtime
COPY --from=build /app/.venv /app/.venv
