FROM python:3.12-slim
WORKDIR /srv/finora
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home finora
COPY app.py finance.py ./
COPY templates templates
COPY static static
RUN mkdir instance && chown finora instance
USER finora
EXPOSE 8080
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health',timeout=3)"
CMD ["python","-u","app.py","--host","0.0.0.0"]
