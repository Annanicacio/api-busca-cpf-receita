from fastapi import FastAPI
from app.routers.v1.cpf_router import router as cpf_router


app = FastAPI(title="API Consulta CPF na Receita")

app.include_router(cpf_router)


@app.get("/")
def home():
    return {"API rodando! acesse /docs para testar"}
