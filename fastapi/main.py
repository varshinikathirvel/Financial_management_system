from fastapi import FastAPI
import uvicorn

import database
from records import router as records_router
from user import auth_router, router as user_router


app = FastAPI(title="Finance Management System", version="1.0.0")


@app.on_event("startup")
def on_startup():
    database.tables()


@app.get("/")
def root():
    return {"message": "Finance backend is running", "docs": "/docs"}


app.include_router(user_router)
app.include_router(auth_router)
app.include_router(records_router)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

