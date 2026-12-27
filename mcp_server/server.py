
import os
import sys
import secrets
from pathlib import Path
from datetime import datetime, timedelta

from mcp.server.fastmcp import FastMCP
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.database import SessionLocal
from backend.models import (
    User, Restaurant, Dish, Cart, CartItem,
    FoodOrder, OrderItem, OrderPreview
)

mcp = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    json_response=True
)


def get_db():
    return SessionLocal()


def get_user(db: Session, token: str):
    if not token:
        raise ValueError("Bearer token is required")

    user = db.query(User).filter(User.api_token == token).first()

    if not user:
        raise ValueError("Invalid bearer token")

    return user


def get_cart(db, user_id):
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()

    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


# Normalize allergen names before comparing
def normalize_allergen(value):
    value = str(value).strip().lower()
    value = value.replace("-", "_").replace(" ", "_")

    aliases = {
        "peanut": "peanut",
        "peanuts": "peanut",
        "tree_nut": "tree_nut",
        "tree_nuts": "tree_nut",
        "milk": "milk",
        "dairy": "milk",
        "egg": "egg",
        "eggs": "egg",
        "wheat": "gluten",
        "gluten": "gluten",
        "soy": "soy",
        "soya": "soy",
        "soybean": "soy",
        "soybeans": "soy"
    }

    return aliases.get(value, value)


def has_allergen_conflict(user_allergens, dish_allergens):
    user_set = {
        normalize_allergen(x)
        for x in (user_allergens or [])
    }

    dish_set = {
        normalize_allergen(x)
        for x in (dish_allergens or [])
    }

    return bool(user_set.intersection(dish_set))


def validate_dish(user, dish):
    if not dish:
        raise ValueError("Dish not found")

    diet = (user.diet or "").lower()
    veg_type = (dish.veg_type or "").lower()

    if diet in ("veg", "jain") and veg_type != "veg":
        raise ValueError("Dish violates dietary preference")

    if diet == "eggetarian" and veg_type not in ("veg", "egg", "eggetarian"):
        raise ValueError("Dish violates dietary preference")

    if diet == "jain" and not dish.jain_friendly:
        raise ValueError("Dish is not Jain-friendly")

    if has_allergen_conflict(user.allergens, dish.allergens):
        raise ValueError("Dish contains an allergen from your profile")


def cart_data(db, cart):
    items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    result = []
    total = 0
    restaurant_ids = set()

    for item in items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            continue

        restaurant_ids.add(dish.restaurant_id)
        subtotal = dish.price * item.quantity
        total += subtotal

        result.append({
            "dish_id": dish.id,
            "name": dish.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal,
            "restaurant_id": dish.restaurant_id
        })

    return result, total, restaurant_ids


@mcp.tool()
def search_restaurants(
    token: str,
    city: str = "",
    cuisine: str = "",
    min_rating: float = 0,
    max_price_band: int = 0
) -> dict:
    """Search open restaurants by city, cuisine, rating and price."""

    db = get_db()

    try:
        user = get_user(db, token)
        selected_city = city or user.city

        query = db.query(Restaurant).filter(
            Restaurant.city.ilike(selected_city),
            Restaurant.is_open == True
        )

        if cuisine:
            query = query.filter(
                Restaurant.cuisine.ilike(f"%{cuisine}%")
            )

        if min_rating:
            query = query.filter(Restaurant.rating >= min_rating)

        if max_price_band:
            query = query.filter(
                Restaurant.price_band <= max_price_band
            )

        results = [{
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "rating": r.rating,
            "price_band": r.price_band
        } for r in query.all()]

        return {"count": len(results), "restaurants": results}

    finally:
        db.close()


@mcp.tool()
def get_menu(token: str, restaurant_id: str) -> dict:
    """Get a restaurant menu with dietary and allergen eligibility."""

    db = get_db()

    try:
        user = get_user(db, token)

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant:
            raise ValueError("Restaurant not found")

        dishes = db.query(Dish).filter(
            Dish.restaurant_id == restaurant_id
        ).all()

        results = []

        for dish in dishes:
            try:
                validate_dish(user, dish)
                allowed = True
            except ValueError:
                allowed = False

            results.append({
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens,
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "allowed_for_user": allowed
            })

        return {
            "restaurant": restaurant.name,
            "is_open": restaurant.is_open,
            "dishes": results
        }

    finally:
        db.close()


@mcp.tool()
def add_to_cart(token: str, dish_id: str, quantity: int = 1) -> dict:
    """Add a permitted dish to the user's cart."""

    db = get_db()

    try:
        user = get_user(db, token)

        if quantity < 1:
            raise ValueError("Quantity must be at least 1")

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if not dish:
            raise ValueError("Dish not found")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise ValueError("Restaurant is closed")

        validate_dish(user, dish)

        cart = get_cart(db, user.id)

        items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        for item in items:
            old_dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if old_dish and old_dish.restaurant_id != dish.restaurant_id:
                raise ValueError(
                    "Cart can contain only one restaurant"
                )

        item = db.query(CartItem).filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id
        ).first()

        if item:
            item.quantity += quantity
        else:
            db.add(CartItem(
                cart_id=cart.id,
                dish_id=dish_id,
                quantity=quantity
            ))

        db.commit()

        return {
            "message": "Added to cart",
            "dish_id": dish_id
        }

    finally:
        db.close()


@mcp.tool()
def view_cart(token: str) -> dict:
    """View the user's cart and total."""

    db = get_db()

    try:
        user = get_user(db, token)
        cart = get_cart(db, user.id)

        items, total, _ = cart_data(db, cart)

        return {
            "items": items,
            "total": total,
            "budget": user.budget,
            "within_budget": total <= user.budget
        }

    finally:
        db.close()


@mcp.tool()
def preview_order(token: str) -> dict:
    """Preview the cart and generate a short-lived confirmation ID."""

    db = get_db()

    try:
        user = get_user(db, token)
        cart = get_cart(db, user.id)

        items, total, restaurant_ids = cart_data(db, cart)

        if not items or len(restaurant_ids) != 1:
            raise ValueError(
                "Cart must contain items from one restaurant"
            )

        # Recheck every dish before preview
        for item in db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all():
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            validate_dish(user, dish)

        if total > user.budget:
            raise ValueError("Order exceeds user's budget")

        if total > 2000:
            raise ValueError(
                "Order exceeds ₹2,000. Explicit confirmation required."
            )

        restaurant_id = next(iter(restaurant_ids))

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise ValueError("Restaurant is closed")

        confirmation_id = secrets.token_urlsafe(24)

        preview = OrderPreview(
            user_id=user.id,
            confirmation_id=confirmation_id,
            total_amount=total,
            restaurant_id=restaurant_id,
            expires_at=datetime.utcnow() + timedelta(minutes=10),
            used=False
        )

        db.add(preview)
        db.commit()

        return {
            "confirmation_id": confirmation_id,
            "expires_in_minutes": 10,
            "restaurant": restaurant.name,
            "items": items,
            "total": total,
            "message": (
                "Show this preview and ask the user to confirm "
                "before placing the order."
            )
        }

    finally:
        db.close()


@mcp.tool()
def place_order(token: str, confirmation_id: str) -> dict:
    """Place an order only with a valid, unused confirmation ID."""

    db = get_db()

    try:
        user = get_user(db, token)

        preview = db.query(OrderPreview).filter(
            OrderPreview.confirmation_id == confirmation_id,
            OrderPreview.user_id == user.id
        ).first()

        if not preview or preview.used:
            raise ValueError(
                "Invalid or already used confirmation ID"
            )

        if datetime.utcnow() > preview.expires_at:
            raise ValueError("Confirmation ID expired")

        cart = get_cart(db, user.id)

        items, total, restaurant_ids = cart_data(db, cart)

        if not items or len(restaurant_ids) != 1:
            raise ValueError("Cart changed. Preview again.")

        if total != preview.total_amount:
            raise ValueError("Cart changed. Preview again.")

        if next(iter(restaurant_ids)) != preview.restaurant_id:
            raise ValueError(
                "Cart restaurant changed. Preview again."
            )

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == preview.restaurant_id
        ).first()

        if not restaurant or not restaurant.is_open:
            raise ValueError("Restaurant is closed")

        # Final dietary and allergen security check
        cart_items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        for item in cart_items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            validate_dish(user, dish)

        order = FoodOrder(
            user_id=user.id,
            restaurant_id=preview.restaurant_id,
            total_amount=total,
            status="PLACED"
        )

        db.add(order)
        db.flush()

        for item in cart_items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            db.add(OrderItem(
                order_id=order.id,
                dish_id=dish.id,
                dish_name=dish.name,
                quantity=item.quantity,
                price=dish.price
            ))

            db.delete(item)

        preview.used = True

        db.commit()
        db.refresh(order)

        return {
            "order_id": order.id,
            "status": order.status,
            "total": order.total_amount
        }

    finally:
        db.close()


@mcp.tool()
def track_order(token: str, order_id: int) -> dict:
    """Track an order belonging to the authenticated user."""

    db = get_db()

    try:
        user = get_user(db, token)

        order = db.query(FoodOrder).filter(
            FoodOrder.id == order_id,
            FoodOrder.user_id == user.id
        ).first()

        if not order:
            raise ValueError("Order not found")

        return {
            "order_id": order.id,
            "status": order.status,
            "total": order.total_amount,
            "restaurant_id": order.restaurant_id
        }

    finally:
        db.close()


@mcp.tool()
def cancel_order(token: str, order_id: int) -> dict:
    """Cancel an order if its status permits cancellation."""

    db = get_db()

    try:
        user = get_user(db, token)

        order = db.query(FoodOrder).filter(
            FoodOrder.id == order_id,
            FoodOrder.user_id == user.id
        ).first()

        if not order:
            raise ValueError("Order not found")

        if order.status not in ("PLACED", "ACCEPTED"):
            raise ValueError(
                "Order can no longer be cancelled"
            )

        order.status = "CANCELLED"
        db.commit()

        return {
            "order_id": order.id,
            "status": order.status
        }

    finally:
        db.close()


if __name__ == "__main__":
    mcp.settings.host = "127.0.0.1"
    mcp.settings.port = 8001
    mcp.run(transport="streamable-http")
