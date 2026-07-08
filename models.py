from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict , EmailStr

UserRole = Literal["admin", "shipper"]


class UserRegister(BaseModel):
    username: str
    password: str
    full_name: str
    email: str = ""


class ShipperCreate(BaseModel):
    username: str
    password: str
    full_name: str
    email: str = ""


class ForgotPasswordRequest(BaseModel):
    email: str


# class ResetPasswordRequest(BaseModel):
#     email: str
#     otp: str
#     new_password: str
class ResetPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str

class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str

class ForgotPassword(BaseModel):
    username: str
    full_name: str
    new_password: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: str
    username: str
    full_name: str
    role: UserRole
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class GiftItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    description: str = ""
    qty: str = ""
    unit_value: str = ""


class ChallanIn(BaseModel):
    model_config = ConfigDict(extra="allow")

    # Consignment Information
    airway_id: str
    booking_datetime: str = ""
    dhl_awb: str = ""
    origin: str = ""
    docs_description: str = ""
    overseas_agents: str = ""
    customers: str = ""
    payment_mode: str = ""
    invoice_type: str = ""

    # Gift Declaration
    gift_sender_name: str = ""
    gift_receiver_name: str = ""
    gift_occasion: str = ""
    gift_message: str = ""
    gift_declared_value: str = ""
    gift_pieces: str = ""
    gift_weight: str = ""
    gift_items: list[GiftItem] = []
    gift_invoice_total: str = ""

    # Shipper Information
    shipper_contact: str = ""
    shipper_company: str = ""
    shipper_name: str = ""
    shipper_cnic: str = ""
    shipper_ntn: str = ""
    shipper_address: str = ""

    # Consignee Information
    consignee_mobile: str = ""
    consignee_mobile2: str = ""
    consignee_postal: str = ""
    consignee_name: str = ""
    consignee_company: str = ""
    consignee_address: str = ""
    consignee_country: str = ""
    consignee_city: str = ""
    consignee_state: str = ""

    # Shipment Breakdown
    goods_description: str = ""
    goods_pieces: str = ""
    goods_volume: str = ""
    goods_weight: str = ""
    other_charges: str = ""
    discount: str = ""
    total_amount: str = ""
    custom_value: str = ""

    status: str = "Pending"


class ChallanOut(ChallanIn):
    id: str
    created_by: str
    created_by_username: str
    created_at: datetime
