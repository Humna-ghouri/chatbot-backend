from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# CORRECT IMPORTS - match actual filenames
from backend.routes.chat_routes import router as chat_router
from backend.routes.translate_routes import router as translate_router
from backend.routes.resume_routes import router as resume_router
from backend.routes.image_routes import router as image_router
from backend.routes.pdf_routes import router as pdf_router
from backend.routes.voice_routes import router as voice_router
from backend.routes.auth_routes import router as auth_router

app = FastAPI(
    title="Orion AI Backend",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
app.include_router(chat_router) 
app.include_router(translate_router)
app.include_router(resume_router)
app.include_router(image_router)
app.include_router(pdf_router)
app.include_router(voice_router)
app.include_router(auth_router)

@app.get("/")
def home():
    return {
        "message": "Orion AI Backend Running 🚀",
        "version": "1.0.0"
    }

# Run: uvicorn backend.main:app --reload