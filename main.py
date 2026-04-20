from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import edit, logo, campaign
from fastapi.staticfiles import StaticFiles


app = FastAPI(title="AI Design API", version="1.0.0")

app.mount("/images", StaticFiles(directory="artifacts"), name="images")

app.add_middleware(
    CORSMiddleware,
    # allow_origins=[
    #     "http://localhost:3000",
    #     "http://127.0.0.1:3000",
    #     "https://*.vercel.app"
    # ],
    allow_origins=["*"], # for mvp, later we will restrict this one.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(edit.router)
app.include_router(logo.router)
app.include_router(campaign.router)

@app.get("/health")
def health(): return {"status": "ok"}