from fastapi import FastAPI
from api.v1 import auth
from database import engine, Base
import models

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Auth Module Demo")

app.include_router(auth.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Auth Module API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
