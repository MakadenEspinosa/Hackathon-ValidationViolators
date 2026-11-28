from datetime import datetime, timezone
import re

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from pymongo import AsyncMongoClient
from typing import Any

client: AsyncMongoClient = AsyncMongoClient("mongodb://localhost:27017")
db = client["studentAttendance"]
users_collection = db["users"]

app = FastAPI()

CLASS_NAME = "class example"
CLASS_ID = "class-example"


class CardScan(BaseModel):
    uid: str


async def findUser(
    user_id: str | None,
    email: str | None
) -> dict[str, Any] | None:
    if not user_id and not email:
        return None

    query: dict[str, str | None] = {}

    if user_id:
        query = {"_id": user_id}
    else:
        query = {"email": email}

    user: dict[str, Any] | None = await users_collection.find_one(query)
    if user is None:
        return user

    user["_id"] = str(user["_id"])
    return user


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

    user = await findUser(
        user_id=user_id,
        email=email,
    )

    if user == None:
        raise HTTPException(404, detail="User not found")
    return user


@app.post("/users")
async def create_user(user: dict):
    result = await users_collection.insert_one(user)
    user["_id"] = str(result.inserted_id)
    return user


@app.post("/attendance/scan")
async def record_attendance(scan: CardScan):
    uid = "".join(scan.uid.split()).upper()
    if not re.fullmatch(r"([0-9A-F]{2})+", uid):
        raise HTTPException(status_code=400, detail="UID must be an even number of hexadecimal characters")

    # User _id is stored as space-separated byte pairs, e.g. "2A E5 91 4F"
    card_uid = " ".join(uid[i:i + 2] for i in range(0, len(uid), 2))

    user = await users_collection.find_one({"_id": card_uid}, {"_id": 1})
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


@app.get("/entries")
async def get_entries_for_user(
    user_id: str | None = Query(default=None),
    email: str | None = Query(default=None),
):
    if not user_id and not email:
        raise HTTPException(status_code=400, detail="Provide user_id or email")


    user = await findUser(
        user_id=user_id,
        email=email
    )

    #get the user's id
    # find entries from that

