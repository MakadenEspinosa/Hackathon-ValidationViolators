from fastapi import FastAPI
from pymongo import AsyncMongoClient

app = FastAPI()

@app.get("/up")
def read_root():
    return {"Hello": "World"}



