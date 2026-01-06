import base64
import asyncio
import os
import sys  
from fastapi import HTTPException
from playwright.async_api import async_playwright
from app.services.captcha_service import resolver_hcaptcha

async def obter_comprovante_receita(cpf: str, data_nascimento: str):
    
    # DETECÇÃO DE AMBIENTE 
    is_linux = sys.platform.startswith("linux")
    sistema = "LINUX (Docker)" if is_linux else "WINDOWS (Desktop)"
    print(f"--- Iniciando no ambiente: {sistema} para CPF {cpf} ---")
    
    user_data_dir = os.path.abspath("perfil_chrome_receita")
    
    # Lista de argumentos base (funciona nos dois)
    args_navegador = [
        "--start-maximized",
        "--disable-blink-features=AutomationControlled",
        "--disable-infobars",
        "--exclude-switches=enable-automation",
        "--use-fake-ui-for-media-stream",
        "--no-first-run",
        "--disable-popup-blocking",
    ]

    # ADAPTAÇÃO LINUX
    if is_linux:
        # Configurações obrigatórias para Docker não crashar
        print("Aplicando patches de servidor")
        args_navegador.extend([
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-dev-shm-usage", # Evita crash de memória compartilhada
            "--disable-gpu",           # Servidores geralmente não têm GPU
            "--disable-software-rasterizer"
        ])
        # O Docker geralmente usa o Chromium embutido, não o "chrome" do Google
        canal_uso = None 
    else:
        # Configuração Windows
        print("Usando instalação local do Chrome...")
        canal_uso = "chrome" 

    async with async_playwright() as p:
        # Lança o navegador
        # headless=False é usado nos dois pois no Linux, o Dockerfile vai criar uma 'tela falsa' para isso funcionar.
        context = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False, 
            viewport=None,
            channel=canal_uso, 
            args=args_navegador,
            ignore_default_args=["--enable-automation"], # O pulo do gato anti-bot
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        )
        
        page = context.pages[0]

        try:
            print("Navegando...")
            await page.goto('https://servicos.receita.fazenda.gov.br/Servicos/CPF/ConsultaSituacao/ConsultaPublica.asp', timeout=60000)
            
            # PREENCHIMENTO
            print("Preenchendo dados...")
            
            # Espera o campo aparecer (segurança extra para linux lento)
            try:
                await page.wait_for_selector("#txtCPF", state="visible", timeout=15000)
            except:
                raise HTTPException(status_code=500, detail="Site carregou mas formulário não apareceu.")

            await page.locator("#txtCPF").click()
            await page.keyboard.type(cpf, delay=100) 
            
            await page.locator("#txtDataNascimento").click()
            await page.keyboard.type(data_nascimento, delay=100)
            
            # Blur para validação
            await page.mouse.click(100, 500)
            await asyncio.sleep(1)

            # CAPTCHA 
            print("Resolvendo Captcha...")
            if not await resolver_hcaptcha(page):
                 raise HTTPException(status_code=400, detail="Falha no Captcha")

            # INJEÇÃO DE TOKENS 
            print("Sincronizando Tokens...")
            token = await page.evaluate("""() => {
                return document.querySelector('[name="h-captcha-response"]')?.value;
            }""")
            
            if token:
                await page.evaluate("""(t) => {
                    const campos = ["h-captcha-response", "g-recaptcha-response"];
                    campos.forEach(nome => {
                        const el = document.getElementsByName(nome)[0];
                        if (el) {
                            el.value = t;
                            el.dispatchEvent(new Event('input', { bubbles: true }));
                        }
                    });
                }""", token)
                print("Token injetado com segurança.")
            
            await asyncio.sleep(1)

            # ENVIO 
            print("Consultando...")
            botao = page.locator("#id_submit")
            await botao.scroll_into_view_if_needed()
            await botao.click()
            
            print("Aguardando resposta...")
            try:
                await page.wait_for_load_state("networkidle", timeout=20000)
            except: 
                pass

            # Print final de diagnóstico
            if is_linux:
                await page.screenshot(path=f"debug_linux_{cpf}.png", full_page=True)

            content = await page.content()
            if "Comprovante de Situação" in content:
                print("SUCESSO! Comprovante gerado.")
                pdf_bytes = await page.pdf(format="A4")
                return base64.b64encode(pdf_bytes).decode('utf-8')
            
            elif "Anti-Robô" in content or "Denied" in content:
                print("Bloqueio Anti-Robô detectado.")
                raise HTTPException(status_code=429, detail="Bloqueio da Receita.")
            elif "Dados incorretos" in content:
                 raise HTTPException(status_code=422, detail="CPF ou Data incorretos.")
            else:
                print("Resultado inconclusivo.")
                raise HTTPException(status_code=500, detail="Erro ao gerar comprovante.")

        except HTTPException as he:
            raise he
        except Exception as e:
            print(f"Erro: {e}")
            if is_linux: await page.screenshot(path="erro_crash_linux.png")
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            await context.close()