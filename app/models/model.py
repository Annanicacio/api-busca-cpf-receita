from pydantic import BaseModel

#Modelo de entrada de dados na API
class CPFRequests (BaseModel):
    cpf: str
    data_nascimento: str