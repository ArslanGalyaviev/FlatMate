from fastapi import FastAPI

from app import models
from app.database import engine
from app.routers import flats, users

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FlatMate")

app.include_router(users.router)
app.include_router(flats.router)


@app.get("/")
def root():
    return {"message": "FlatMate API"}
