import asyncio
from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.staticfiles import StaticFiles

from api.routes import models
from api.routes import assets
from api.registry import registry 
from shared.config import STATIC_DIR
from api.mongodb import ensure_job_result_indexes, db
from api.routes.results import router as results_router 

from api.orchestrator.events_listener import broker






@asynccontextmanager
async def lifespan(app: FastAPI):
    registry.load()
    await ensure_job_result_indexes(db['job_results'])
    asyncio.create_task(broker.run())
    yield

app = FastAPI(title="AI Backend V0 (fire-and-forget)",lifespan=lifespan)


from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR, check_dir=True),
    name="static",
)


app.include_router(models.router)
app.include_router(assets.router)
app.include_router(results_router)

@app.get("/")
def root():
    return {"message": "AI Model Manager API is running!"}