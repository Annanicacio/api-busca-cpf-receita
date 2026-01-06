import os
import uuid
import random
import asyncio
from ultralytics import YOLO

print("Carregando modelo YOLO...")
try:
    model = YOLO('yolov8m.pt') 
except:
    print("ERRO: Modelo YOLO não encontrado.")

ID_PASSARO = [14] 
ID_MOUSE = [64]

async def clicar_com_insistencia(locator):
    for i in range(5):
        try:
            if await locator.is_visible():
                await locator.click(delay=random.randint(200, 500))
                return True
            else:
                await locator.click(force=True)
                return True
        except:
            await asyncio.sleep(1)
    return False

async def resolver_hcaptcha(page):
    print("INICIANDO RESOLUÇÃO DE CAPTCHA")
    
    # LOCALIZAR O FRAME DO CHECKBOX
    frame_checkbox = None
    print("Procurando iframe do hCaptcha")
    
    for _ in range(15):
        for frame in page.frames:
            try:
                if await frame.locator('#checkbox').count() > 0:
                    frame_checkbox = frame
                    break
            except: pass
        if frame_checkbox: break
        await asyncio.sleep(1)
    
    if not frame_checkbox:
        print("  ERRO: Frame do Checkbox não achado.")
        return False

    # CLICAR NO CHECKBOX
    try:
        checkbox = frame_checkbox.locator('#checkbox')
        if await checkbox.get_attribute('aria-checked') == "true":
            print("Já estava validado!")
            return True

        print("Clicando no checkbox...")
        await clicar_com_insistencia(checkbox)
        await asyncio.sleep(4) # Espera abrir as imagens
    except:
        return False

    # LOOP DE RESOLUÇÃO (ROUND 1, ROUND 2, ETC)
    # Verificamos se validou direto
    try:
        if await frame_checkbox.locator('#checkbox').get_attribute('aria-checked') == "true":
            print("Validado sem imagens!")
            return True
    except: pass

    # Loop para resolver quantas rodadas forem necessárias (max 5 para não ficar infinito)
    for rodada in range(1, 6):
        print(f"   Iniciando Rodada {rodada} do desafio...")
        
        # Localiza frame de imagens (pode mudar a cada rodada)
        frame_desafio = None
        for _ in range(5):
            for frame in page.frames:
                if "hcaptcha" in frame.url and await frame.locator('.prompt-text').count() > 0:
                    frame_desafio = frame
                    break
            if frame_desafio: break
            await asyncio.sleep(1)

        if not frame_desafio:
            # Se não tem frame de desafio, verifica se validou
            if await frame_checkbox.locator('#checkbox').get_attribute('aria-checked') == "true":
                print("   Captcha resolvido com sucesso!")
                return True
            else:
                print("   Janela sumiu mas não validou? Tentando esperar...")
                await asyncio.sleep(2)
                continue

        # LÓGICA DO YOLO (Repetida a cada rodada) 
        try:
            # Lê a pergunta de novo (ela pode mudar de passaro para mouse)
            prompt_ele = frame_desafio.locator('.prompt-text')
            texto_pergunta = await prompt_ele.inner_text()
            pergunta_lower = texto_pergunta.lower()
            print(f"    Pergunta Atual: '{texto_pergunta}'")

            ids_alvo = ID_MOUSE 
            nome_alvo = "mouse"
            
            if any(x in pergunta_lower for x in ["passaro", "pássaro", "bird", "abrigar"]):
                ids_alvo = ID_PASSARO
                nome_alvo = "passaro"
            elif any(x in pergunta_lower for x in ["mouse", "rato", "usado com"]):
                ids_alvo = ID_MOUSE
                nome_alvo = "mouse"
            
            # Print e Predição
            if not os.path.exists("temp_captchas"): os.makedirs("temp_captchas")
            nome_arquivo = f"temp_captchas/rodada_{rodada}_{uuid.uuid4()}.png"
            await frame_desafio.locator('body').screenshot(path=nome_arquivo)

            results = model.predict(nome_arquivo, conf=0.12, verbose=False)
            
            cliques = 0
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    if cls_id in ids_alvo:
                        x1, y1, x2, y2 = box.xyxy[0]
                        centro_x = (x1 + x2) / 2
                        centro_y = (y1 + y2) / 2
                        
                        print(f"      Clicando em {nome_alvo} ({centro_x:.0f}, {centro_y:.0f})")
                        await frame_desafio.locator('body').click(
                            position={"x": float(centro_x), "y": float(centro_y)}
                        )
                        cliques += 1
                        await asyncio.sleep(random.uniform(0.3, 0.7))

            # Clica no botão (Próximo ou Verificar)
            btn = frame_desafio.locator('.button-submit')
            print("Clicando em Próximo/Verificar...")
            await btn.click()
            
            # Espera carregar a próxima fase ou fechar
            await asyncio.sleep(3)
            
            # Se a janela de desafio sumiu, retorna sucesso no próximo loop
            if await frame_desafio.locator('.prompt-text').count() == 0:
                # Checagem final
                await asyncio.sleep(1)
                if await frame_checkbox.locator('#checkbox').get_attribute('aria-checked') == "true":
                    return True
            
        except Exception as e:
            print(f"Erro na rodada {rodada}: {e}")
            # Tenta clicar no botão verde pra ver se passa
            try: await frame_desafio.locator('.button-submit').click()
            except: pass

    print("Excedeu limite de rodadas.")
    return False
