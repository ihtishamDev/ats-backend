from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME   = os.getenv("MONGO_DB_NAME", "ats_db")

client = AsyncIOMotorClient(
    MONGO_URI,
    tz_aware=True
)
db     = client[DB_NAME]

users_col    = db["users"]
challans_col = db["challans"]
otp_col      = db["password_resets"]


async def init_indexes():
    await users_col.create_index("username", unique=True)
    await challans_col.create_index("airway_id", unique=True)
    # OTP documents auto-delete after 600 seconds (10 minutes)
    await otp_col.create_index("expires_at", expireAfterSeconds=0)