from fastapi import APIRouter, HTTPException
from app.models.model import CPFRequests
from app.services.receita_service import obter_comprovante_receita


router = APIRouter()


@router.post("/consultar-cpf")
async def consultar_cpf_endpoint(dados: CPFRequests):
    """ Função que recebe os dados e devolve o cpf em formato base64

    Args:
        dados (CPFRequests): recebe o cpf e a data de nascimento do usuário para inserir na receita

    Returns:
        base64: retorna o cpf em base 64
    """
    try:
        # Chama o serviço isolado
        resultado_base64 = await obter_comprovante_receita(
            dados.cpf, dados.data_nascimento
        )
        return {"pdf_base64": resultado_base64}

    except Exception as e:
        # Captura erros vindos do serviço (Captcha falhou, Dados inválidos, etc)
        error_msg = str(e)
        status = 500

        if "Dados incorretos" in error_msg:
            status = 400
        elif "Anti-Robô" in error_msg:
            status = 429  # Too Many Requests / Bloqueio

        raise HTTPException(status_code=status, detail=error_msg)
