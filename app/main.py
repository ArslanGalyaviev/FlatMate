from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import models
from app.database import engine
from app.routers import admin, applications, contracts, flats, matching, users
from app.storage import create_buckets


@asynccontextmanager
async def lifespan(app: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    create_buckets()
    yield


app = FastAPI(title="FlatMate", lifespan=lifespan)

app.include_router(users.router)
app.include_router(flats.router)
app.include_router(admin.router)
app.include_router(matching.router)
app.include_router(applications.router)
app.include_router(contracts.router)

app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/", include_in_schema=False)
def root():
    return FileResponse("frontend/index.html")
