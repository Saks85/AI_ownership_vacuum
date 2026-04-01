from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as provenance_router
from app.database import Base, engine

app = FastAPI(title="Multi-Modal IP Provenance API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)
app.include_router(provenance_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
