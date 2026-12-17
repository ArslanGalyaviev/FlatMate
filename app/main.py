from fastapi import FastAPI

from app import models
from app.database import engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FlatMate")


@app.get("/")
def root():
    return {"message": "FlatMate API"}
