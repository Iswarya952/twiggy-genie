
import json
from pathlib import Path

from backend.database import Base, engine, SessionLocal
from backend.models import Restaurant, Dish

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"


def load_json(filename):
    file_path = DATASET_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_restaurants(db):
    restaurants = load_json("restaurants.json")

    for item in restaurants:
        existing = db.get(Restaurant, item["id"])

        if existing:
            continue

        restaurant = Restaurant(**item)
        db.add(restaurant)

    db.commit()
    print(f"Loaded {len(restaurants)} restaurants")


def seed_dishes(db):
    dishes = load_json("dishes.json")

    for item in dishes:
        existing = db.get(Dish, item["id"])

        if existing:
            continue

        dish = Dish(**item)
        db.add(dish)

    db.commit()
    print(f"Loaded {len(dishes)} dishes")


def seed_database():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        seed_restaurants(db)
        seed_dishes(db)
        print("Dataset import completed successfully!")

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
