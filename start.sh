#!/bin/bash

# Limpa a "tranca" do Chrome antigo se existir
rm -rf /app/perfil_chrome_receita/SingletonLock
rm -rf /app/perfil_chrome_receita/SingletonCookie

# Inicia o servidor com o monitor virtual (xvfb)
# O exec garante que o python assuma o processo principal
exec xvfb-run -a uvicorn app.main:app --host 0.0.0.0 --port 8000