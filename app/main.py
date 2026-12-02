from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  (l'import suffit à enregistrer les tables)
from app.database import create_db_and_tables
from app.routers import users, products,closing_days, menus, orders


@asynccontextmanager
async def lifespan(app: FastAPI):
    # création des tables
    create_db_and_tables()
    yield


app = FastAPI(
    title="Pol-eat-heck API",
    description="API pour l'application de menus et réservations",
    version="1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(users.auth_router)
app.include_router(products.router)
app.include_router(closing_days.router)
app.include_router(menus.router)
app.include_router(orders.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}


FRONT_DIR = Path(__file__).resolve().parent.parent.parent / "4a-isi-projet-front"
if FRONT_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONT_DIR), html=True), name="front")