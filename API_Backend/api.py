from datetime import datetime, timezone
import re

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from pymongo import AsyncMongoClient

client = AsyncMongoClient("mongodb://localhost:27017")
db = client["studentAttendance"]
users_collection = db["users"]

app = FastAPI()

CLASS_NAME = "class example"
CLASS_ID = "class-example"


class CardScan(BaseModel):
    uid: str


@app.get("/up")
def read_root():
    return {"Hello": "World"}


@app.get("/users")
async def get_user(
    user_id: str | None = Query(default=None),
    email: str | None = Query(default=None),
):
    if not user_id and not email:
        raise HTTPException(status_code=400, detail="Provide user_id or email")

    if user_id:
        try:
            query = {"_id": ObjectId(user_id)}
        except InvalidId:
            raise HTTPException(status_code=400, detail="Invalid user_id format")
    else:
        query = {"email": email}

    user = await users_collection.find_one(query)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    user["_id"] = str(user["_id"])
    return user


@app.post("/users")
async def create_user(user: dict):
    result = await users_collection.insert_one(user)
    user["_id"] = str(result.inserted_id)
    return user


@app.post("/attendance/scan")
async def record_attendance(scan: CardScan):
    uid = "".join(scan.uid.split()).upper()
    if not re.fullmatch(r"[0-9A-F]+", uid):
        raise HTTPException(status_code=400, detail="UID must contain only hexadecimal characters")

    user = await users_collection.find_one({"cardUid": uid}, {"_id": 1})
    if user is None:
        raise HTTPException(status_code=404, detail="No user is registered for this card")

    now = datetime.now(timezone.utc)
    attendance = {
        "userId": str(user["_id"]),
        "className": CLASS_NAME,
        "classId": CLASS_ID,
        "date": now.date().isoformat(),
        "time": now.strftime("%H:%M:%S"),
    }

    result = await users_collection.update_one(
        {"_id": user["_id"]},
        {"$push": {"attendance": attendance}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")

    return {"message": "Attendance recorded", "attendance": attendance}
