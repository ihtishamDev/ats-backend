from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from auth_utils import hash_password, require_admin, user_to_out
from database import users_col
from models import ShipperCreate, UserOut

router = APIRouter()


@router.get("/", response_model=list[UserOut])
async def get_shippers(admin: UserOut = Depends(require_admin)):
    shippers = await users_col.find({"role": "shipper"}).to_list(length=None)
    return [user_to_out(u) for u in shippers]


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_shipper(
    payload: ShipperCreate, admin: UserOut = Depends(require_admin)
):
    user_doc = {
        "username": payload.username,
        "password": hash_password(payload.password),
        "full_name": payload.full_name,
        "role": "shipper",
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = await users_col.insert_one(user_doc)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        )
    user_doc["_id"] = result.inserted_id
    return user_to_out(user_doc)


@router.delete("/{user_id}")
async def delete_shipper(user_id: str, admin: UserOut = Depends(require_admin)):
    try:
        oid = ObjectId(user_id)
    except InvalidId:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    result = await users_col.delete_one({"_id": oid, "role": "shipper"})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return {"message": "Shipper removed successfully"}
