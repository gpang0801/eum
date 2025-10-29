from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import policies, users, simulations
from app.core.config import settings

app = FastAPI(
    title="입법예고안 시뮬레이션 API",
    description="국민을 위한 정책 시뮬레이션 플랫폼",
    version="0.1.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(policies.router, prefix="/api/policies", tags=["정책"])
app.include_router(users.router, prefix="/api/users", tags=["사용자"])
app.include_router(simulations.router, prefix="/api/simulations", tags=["시뮬레이션"])

@app.get("/")
async def root():
    return {
        "message": "입법예고안 시뮬레이션 API",
        "version": "0.1.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
