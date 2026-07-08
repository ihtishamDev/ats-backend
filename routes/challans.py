from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from auth_utils import get_current_user
from database import challans_col
from models import ChallanIn, ChallanOut, UserOut

router = APIRouter()


def challan_to_out(doc: dict) -> dict:
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.get("/", response_model=list[ChallanOut])
async def get_challans(
    user_id: str | None = None, current_user: UserOut = Depends(get_current_user)
):
    if current_user.role == "admin":
        query = {"created_by": user_id} if user_id else {}
    else:
        query = {"created_by": current_user.id}

    challans = await challans_col.find(query).sort("created_at", -1).to_list(length=None)
    return [challan_to_out(c) for c in challans]


@router.get("/{airway_id}", response_model=ChallanOut)
async def get_challan(airway_id: str, current_user: UserOut = Depends(get_current_user)):
    challan = await challans_col.find_one({"airway_id": airway_id})
    if not challan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challan not found")

    if current_user.role != "admin" and challan["created_by"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return challan_to_out(challan)


@router.post("/", response_model=ChallanOut, status_code=status.HTTP_201_CREATED)
async def create_challan(payload: ChallanIn, current_user: UserOut = Depends(get_current_user)):
    challan_doc = payload.model_dump()
    challan_doc.update(
        {
            "created_by": current_user.id,
            "created_by_username": current_user.username,
            "created_at": datetime.now(timezone.utc),
        }
    )

    try:
        result = await challans_col.insert_one(challan_doc)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A challan with this Airway ID already exists",
        )
    challan_doc["_id"] = result.inserted_id
    return challan_to_out(challan_doc)


@router.put("/{airway_id}", response_model=ChallanOut)
async def update_challan(
    airway_id: str, payload: ChallanIn, current_user: UserOut = Depends(get_current_user)
):
    challan = await challans_col.find_one({"airway_id": airway_id})
    if not challan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challan not found")

    if current_user.role != "admin" and challan["created_by"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    update_data = payload.model_dump()
    update_data.pop("airway_id", None)
    await challans_col.update_one({"airway_id": airway_id}, {"$set": update_data})

    updated = await challans_col.find_one({"airway_id": airway_id})
    return challan_to_out(updated)


@router.delete("/{airway_id}")
async def delete_challan(airway_id: str, current_user: UserOut = Depends(get_current_user)):
    challan = await challans_col.find_one({"airway_id": airway_id})
    if not challan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challan not found")

    if current_user.role != "admin" and challan["created_by"] != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    await challans_col.delete_one({"airway_id": airway_id})
    return {"message": "Challan deleted successfully"}
