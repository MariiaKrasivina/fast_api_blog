from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.database import engine, Base
from app.Models import models
from app.routers import auth, users, posts, comments, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create tables on startup, close DB connection on shutdown"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print("✅ Таблицы созданы в базе данных")
    
    yield
    
    await engine.dispose()
    print("🔌 Соединение с БД закрыто")


app = FastAPI(
    title="Социальная сеть",
    description="API для социальной сети с постами, комментариями и лайками",
    version="1.0.0",
    lifespan=lifespan
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(admin.router, prefix="/api")


@app.get("/")
async def root():
    """Serve index.html"""
    return FileResponse("static/index.html")


