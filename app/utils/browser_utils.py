import asyncio
import random


async def clicar_com_insistencia(locator, timeout=5000):
    """
    Tenta clicar repetidamente se algo estiver na frente (overlay/loading).
    Isso resolve o erro 'intercepts pointer events'.
    """
    for i in range(5):  # Tenta 5 vezes
        try:
            # Tenta clicar. Se falhar, captura o erro.
            await locator.click(delay=random.randint(200, 500))
            return True
        except Exception as e:
            if "intercepts pointer events" in str(e):
                print(f"Algo está na frente do botão. Esperando sair... ({i+1}/5)")
                await asyncio.sleep(1)  # Espera 1s a "cortina" sumir
            else:
                # Tenta força bruta se for outro erro
                try:
                    await locator.click(force=True)
                    return True
                except:
                    print(f"Erro de clique: {e}")
    return False
