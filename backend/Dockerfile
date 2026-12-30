# Backend-only container. The frontend is a static Vite build and is
# intentionally not bundled here -- serve it separately (e.g. via any
# static host or nginx) or run it with `npm run dev` against this
# container's exposed port during development.
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
COPY backend/requirements.txt /app/backend-requirements.txt
RUN pip install --no-cache-dir -r requirements.txt -r backend-requirements.txt

# Core modules live one directory up from backend/ in this repo; copy the
# whole project so backend/app.py's `sys.path.insert` relative import
# (`from capture_integrity import ...`) resolves the same way it does
# when run locally, rather than special-casing the Docker layout.
COPY . /app

WORKDIR /app/backend
EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
