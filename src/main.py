from fastapi import FastAPI, HTTPException, Depends, Body
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from typing import Annotated
from contextlib import asynccontextmanager
import pandas as pd

from .model import load_model, load_encoder


ml_models = {}

# ================================
# Lifespan: executa ao iniciar e finalizar a app
# ================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🔄 Carregando modelos na inicialização...")

    ml_models["encoder"] = load_encoder()
    ml_models["model"] = load_model()

    print("✅ Modelos carregados com sucesso.")

    yield   # <-- Aqui o FastAPI inicia a aplicação


app = FastAPI(lifespan=lifespan)

# ================================
# Autenticação
# ================================
bearer = HTTPBearer()

def get_username_for_token(token):
    if token == "abc123":
        return "pedro1"
    return None

async def validate_token(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    token = credentials.credentials
    username = get_username_for_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token")
    return {"username": username}


# ================================
# Modelo Pydantic
# ================================
class Person(BaseModel):
    age: int
    job: str
    marital: str
    education: str
    balance: int
    housing: str
    duration: int
    campaign: int


# ================================
# Rotas
# ================================
@app.get("/")
async def root():
    return {"message": "Model API is alive!"}


@app.post("/predict")
async def predict(
    person: Annotated[
        Person,
        Body(
            examples=[
                {
                    "age": 42,
                    "job": "entrepreneur",
                    "marital": "married",
                    "education": "primary",
                    "balance": 558,
                    "housing": "yes",
                    "duration": 186,
                    "campaign": 2,
                }
            ],
        ),
    ],
    user=Depends(validate_token),
):
    encoder = ml_models["encoder"]
    model = ml_models["model"]

    df_person = pd.DataFrame([person.model_dump()])
    person_transformed = encoder.transform(df_person)

    pred_raw = model.predict(person_transformed)[0]
    pred = int(pred_raw)  # garante serialização

    return {
        "prediction": pred,
        "username": user["username"],
    }