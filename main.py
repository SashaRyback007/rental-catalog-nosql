import os
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from bson import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pymongo import MongoClient

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "rental_catalog_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "listings")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

app = FastAPI(title="Rental Catalog NoSQL API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def serve_html(filename: str) -> FileResponse:
    file_path = STATIC_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Сторінку {filename} не знайдено")
    return FileResponse(file_path)


def parse_object_id(listing_id: str) -> ObjectId:
    try:
        return ObjectId(listing_id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Некоректний формат ID документа")


def normalize_amenities(amenities: Optional[List[str]]) -> List[str]:
    if not amenities:
        return []
    cleaned: List[str] = []
    for item in amenities:
        for part in item.split(","):
            val = part.strip().lower()
            if val and val not in cleaned:
                cleaned.append(val)
    return cleaned


def serialize_doc(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


class AddressModel(BaseModel):
    city: str = Field(..., min_length=1)
    district: str = Field(..., min_length=1)
    street: str = Field(..., min_length=1)


class ListingCreate(BaseModel):
    title: str = Field(..., min_length=2)
    property_type: str = Field(default="apartment")
    price: float = Field(..., gt=0)
    currency: str = Field(default="UAH")
    is_available: bool = Field(default=True)
    rooms: int = Field(..., ge=0)
    area_sqm: Optional[float] = Field(default=None, gt=0)
    address: AddressModel
    amenities: List[str] = Field(default_factory=list)


class ListingUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2)
    price: Optional[float] = Field(default=None, gt=0)
    is_available: Optional[bool] = None
    rooms: Optional[int] = Field(default=None, ge=0)
    amenities: Optional[List[str]] = None


class ReviewCreate(BaseModel):
    author: str = Field(..., min_length=1)
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=1)


@app.get("/")
def page_catalog():
    return serve_html("index.html")


@app.get("/create")
def page_create():
    return serve_html("create.html")


@app.get("/listing")
def page_listing_details():
    return serve_html("listing.html")


@app.post("/api/listings", status_code=201)
def create_listing(payload: ListingCreate):
    doc = payload.model_dump()
    doc["amenities"] = normalize_amenities(doc.get("amenities"))
    doc["extra_specs"] = {}
    doc["reviews"] = []
    doc["created_at"] = datetime.now(timezone.utc).isoformat()

    result = collection.insert_one(doc)
    created = collection.find_one({"_id": result.inserted_id})
    return serialize_doc(created)


@app.get("/api/listings")
def get_listings(
    city: Optional[str] = None,
    district: Optional[str] = None,
    property_type: Optional[str] = None,
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    rooms: Optional[int] = Query(default=None, ge=0),
    is_available: Optional[bool] = None,
    amenities: Optional[List[str]] = Query(default=None),
):
    query: dict = {}

    if city and city.strip():
        query["address.city"] = {"$regex": f"^{city.strip()}$", "$options": "i"}
    if district and district.strip():
        query["address.district"] = {"$regex": f"^{district.strip()}$", "$options": "i"}
    if property_type and property_type.strip():
        query["property_type"] = property_type.strip()
    if rooms is not None:
        query["rooms"] = rooms
    if is_available is not None:
        query["is_available"] = is_available

    if min_price is not None or max_price is not None:
        price_query: dict = {}
        if min_price is not None:
            price_query["$gte"] = min_price
        if max_price is not None:
            price_query["$lte"] = max_price
        query["price"] = price_query

    normalized_amenities = normalize_amenities(amenities)
    if normalized_amenities:
        query["amenities"] = {"$all": normalized_amenities}

    cursor = collection.find(query).sort("created_at", -1)
    return [serialize_doc(doc) for doc in cursor]


@app.get("/api/listings/{listing_id}")
def get_listing_by_id(listing_id: str):
    oid = parse_object_id(listing_id)
    doc = collection.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Оголошення не знайдено")
    return serialize_doc(doc)


@app.patch("/api/listings/{listing_id}")
def update_listing(listing_id: str, payload: ListingUpdate):
    oid = parse_object_id(listing_id)
    raw_updates = payload.model_dump(exclude_none=True)

    if not raw_updates:
        raise HTTPException(status_code=400, detail="Не передано жодного поля для оновлення")

    if "amenities" in raw_updates:
        raw_updates["amenities"] = normalize_amenities(raw_updates["amenities"])

    updated = collection.find_one_and_update(
        {"_id": oid},
        {"$set": raw_updates},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Оголошення не знайдено")
    return serialize_doc(updated)


@app.post("/api/listings/{listing_id}/reviews", status_code=201)
def add_review(listing_id: str, review: ReviewCreate):
    oid = parse_object_id(listing_id)
    updated = collection.find_one_and_update(
        {"_id": oid},
        {"$push": {"reviews": review.model_dump()}},
        return_document=True,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Оголошення не знайдено")
    return serialize_doc(updated)


@app.delete("/api/listings/{listing_id}")
def delete_listing(listing_id: str):
    oid = parse_object_id(listing_id)
    deleted = collection.find_one_and_delete({"_id": oid})
    if not deleted:
        raise HTTPException(status_code=404, detail="Оголошення не знайдено")
    return {"deleted": True, "id": listing_id}