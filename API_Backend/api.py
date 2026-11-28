from datetime import datetime, timezone
import re

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pymongo import AsyncMongoClient
from typing import Any
from uuid import uuid4

client: AsyncMongoClient = AsyncMongoClient("mongodb://localhost:27018")
db = client["studentAttendance"]
users_collection = db["users"]
entries_collection = db["entries"]

app = FastAPI()

CLASS_NAME = "class example"
CLASS_ID = "class-example"

ORIGINS = [
    'http://localhost:5173'
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
    if not re.fullmatch(r"[0-9A-F]+", uid):
        raise HTTPException(
            status_code=400,
            detail="UID must contain only hexadecimal characters",
        )

    # Adjust the filter if card UIDs are stored in a separate mapping collection
    user = await users_collection.find_one({"_id": uid}, {"_id": 1})
    if user is None:
        raise HTTPException(
            status_code=404,
            detail="No user is registered for this card",
        )

    user_id = str(user["_id"])
    now = datetime.now(timezone.utc)

    entry = {
        "id": str(uuid4()),
        "userId": user_id,
        "classId": CLASS_ID,
        "className": CLASS_NAME,
        "scanTime": now,
    }

    await entries_collection.insert_one(entry)

    # Convert datetime to ISO string for JSON serialization in the response
    response_entry = {
        **entry,
        "_id": str(entry["_id"]),
        "scanTime": now.isoformat(),
    }
    return {"message": "Attendance recorded", "entry": response_entry}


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

    if user == None:
        return []

    id = user.get("_id")

    if id == None:
        raise HTTPException(status_code=422, detail="User is missing id")

    query = {"userId": id}
    cursor = entries_collection.find(query)
    scans = await cursor.to_list()

    return [
        {**scan, "_id": str(scan["_id"])} if "_id" in scan else scan
        for scan in scans
    ]

