# Run the framework (and the code it tests) in an isolated container:
#   docker build -t mas-debugger .
#   docker run --rm mas-debugger                                   # offline experiment
#   docker run --rm -e ANTHROPIC_API_KEY mas-debugger python main.py experiment --provider anthropic --model claude-haiku-5-5
#   docker run --rm -p 8000:8000 mas-debugger python main.py serve --host 0.0.0.0   # FastAPI on :8000
#   docker run --rm -p 8501:8501 mas-debugger streamlit run app.py --server.address 0.0.0.0
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py"]
