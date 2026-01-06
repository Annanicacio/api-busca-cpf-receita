FROM python:3.9-slim

# 1. Garante logs imediatos
ENV PYTHONUNBUFFERED=1
WORKDIR /app

# 2. Instalação do Sistema
# CORREÇÃO: Trocamos 'libgl1-mesa-glx' por 'libgl1' que é o nome moderno
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    xvfb \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# 3. Dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install ultralytics

# 4. Navegadores
RUN playwright install chromium && \
    playwright install-deps chromium

# 5. Copia o Código
COPY . .

# 6. Cria o script de inicialização
RUN echo '#!/bin/bash' > start.sh && \
    echo 'rm -rf /app/perfil_chrome_receita/SingletonLock' >> start.sh && \
    echo 'rm -rf /app/perfil_chrome_receita/SingletonCookie' >> start.sh && \
    echo 'echo "--- [START] Limpeza concluida. Iniciando API... ---"' >> start.sh && \
    echo 'exec xvfb-run -a uvicorn app.main:app --host 0.0.0.0 --port 8000' >> start.sh && \
    chmod +x start.sh

# 7. Comando final
CMD ["./start.sh"]