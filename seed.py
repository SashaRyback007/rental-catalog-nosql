import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "rental_catalog_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "listings")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

ALL_AMENITIES = [
    "wifi",
    "washing_machine",
    "generator",
    "heating",
    "balcony",
    "air_conditioning",
    "coworking_zone",
    "security",
    "dishwasher",
    "parking",
]

LOCATIONS = [
    ("Львів", "Галицький", "вул. Дорошенка"),
    ("Львів", "Галицький", "вул. Коперника"),
    ("Львів", "Галицький", "вул. Шота Руставелі"),
    ("Львів", "Франківський", "вул. Володимира Великого"),
    ("Львів", "Франківський", "вул. Наукова"),
    ("Львів", "Франківський", "вул. Княгині Ольги"),
    ("Львів", "Сихівський", "просп. Червоної Калини"),
    ("Львів", "Сихівський", "вул. Зелена"),
    ("Львів", "Сихівський", "вул. Зубрівська"),
    ("Львів", "Личаківський", "вул. Пасічна"),
    ("Львів", "Личаківський", "вул. Пекарська"),
    ("Львів", "Шевченківський", "просп. В'ячеслава Чорновола"),
    ("Львів", "Шевченківський", "вул. Липинського"),
    ("Львів", "Залізничний", "вул. Городоцька"),
    ("Львів", "Залізничний", "пл. Двірцева"),
    ("Київ", "Шевченківський", "вул. Богдана Хмельницького"),
    ("Київ", "Подільський", "вул. Верхній Вал"),
    ("Київ", "Солом'янський", "просп. Берестейський"),
    ("Київ", "Печерський", "вул. Євгена Коновальця"),
    ("Київ", "Оболонський", "просп. Оболонський"),
    ("Харків", "Київський", "вул. Сумська"),
    ("Харків", "Шевченківський", "просп. Науки"),
    ("Одеса", "Приморський", "вул. Дерибасівська"),
    ("Одеса", "Київський", "вул. Академіка Корольова"),
    ("Івано-Франківськ", "Центральний", "вул. Незалежності"),
]

SAMPLE_REVIEWS = [
    {"author": "Марія", "rating": 5, "comment": "Світле помешкання, зручна транспортна розв'язка"},
    {"author": "Андрій", "rating": 4, "comment": "Хороший варіант для студентів, поруч зупинка"},
    {"author": "Олена", "rating": 5, "comment": "Тепло, чисто та привітні власники"},
    {"author": "Ігор", "rating": 4, "comment": "Стабільний інтернет і зручна локація"},
    {"author": "Соломія", "rating": 5, "comment": "Комфортні умови для роботи та навчання"},
]


def build_listings(count: int = 50) -> list[dict]:
    base_time = datetime.now(timezone.utc)
    listings: list[dict] = []

    for idx in range(1, count + 1):
        city, district, street = LOCATIONS[(idx - 1) % len(LOCATIONS)]

        if idx % 4 == 0:
            prop_type = "dormitory"
            rooms = 1
            area_sqm = 16 + (idx % 10)
            price = 2800 + ((idx * 350) % 4200)
            title = f"Кімната у студентському гуртожитку #{idx}"
        elif idx % 3 == 0:
            prop_type = "studio"
            rooms = 1
            area_sqm = 25 + (idx % 16)
            price = 9200 + ((idx * 750) % 10500)
            title = f"Сучасна студія #{idx} у районі {district}"
        else:
            prop_type = "apartment"
            rooms = 1 + (idx % 3)
            area_sqm = 34 + rooms * 14 + (idx % 12)
            price = 11000 + rooms * 3500 + ((idx * 600) % 9000)
            title = f"{rooms}-кімнатна квартира #{idx} ({district} р-н)"

        amenities = ["wifi"]
        for offset in range(1, 1 + (idx % 5)):
            tag = ALL_AMENITIES[(idx + offset) % len(ALL_AMENITIES)]
            if tag not in amenities:
                amenities.append(tag)

        floor = 1 + (idx % 12)
        total_floors = max(floor + (idx % 6), 5)

        reviews = []
        if idx % 2 == 0:
            reviews.append(SAMPLE_REVIEWS[idx % len(SAMPLE_REVIEWS)])
        if idx % 6 == 0:
            reviews.append(SAMPLE_REVIEWS[(idx + 2) % len(SAMPLE_REVIEWS)])

        doc = {
            "title": title,
            "property_type": prop_type,
            "price": price,
            "currency": "UAH",
            "is_available": idx % 5 != 0,
            "rooms": rooms,
            "area_sqm": area_sqm,
            "address": {
                "city": city,
                "district": district,
                "street": f"{street}, {10 + idx}",
            },
            "amenities": amenities,
            "extra_specs": {
                "floor": floor,
                "total_floors": total_floors,
                "pets_allowed": idx % 3 == 0,
                "shared_kitchen": prop_type == "dormitory",
            },
            "reviews": reviews,
            "created_at": (base_time - timedelta(hours=count - idx)).isoformat(),
        }
        listings.append(doc)

    return listings


def seed_database():
    sample_listings = build_listings(50)
    collection.delete_many({})
    result = collection.insert_many(sample_listings)

    collection.create_index([("address.city", ASCENDING)])
    collection.create_index([("address.district", ASCENDING)])
    collection.create_index([("price", ASCENDING)])
    collection.create_index([("rooms", ASCENDING)])
    collection.create_index([("amenities", ASCENDING)])

    print(f"Успішно додано {len(result.inserted_ids)} оголошень та створено індекси.")


if __name__ == "__main__":
    seed_database()