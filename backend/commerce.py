
import math
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import (
    User, Restaurant, Dish, Cart, CartItem,
    FoodOrder, OrderItem, OrderPreview
)

router = APIRouter(prefix="/api", tags=["Commerce"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_user(
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Bearer token required"
        )

    token = authorization.replace("Bearer ", "", 1).strip()

    user = db.query(User).filter(
        User.api_token == token
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    return user


def get_or_create_cart(db, user_id):
    cart = db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()

    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


# Normalize allergen names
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
        normalize_allergen(a)
        for a in (user_allergens or [])
    }

    dish_set = {
        normalize_allergen(a)
        for a in (dish_allergens or [])
    }

    return bool(user_set.intersection(dish_set))


def check_dish_allowed(user, dish):
    diet = (user.diet or "").lower()
    veg_type = (dish.veg_type or "").lower()

    if diet in ("veg", "jain") and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your dietary preference"
        )

    if diet == "eggetarian" and veg_type not in (
        "veg", "egg", "eggetarian"
    ):
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your dietary preference"
        )

    if diet == "jain" and not dish.jain_friendly:
        raise HTTPException(
            status_code=400,
            detail="This dish is not Jain-friendly"
        )

    if has_allergen_conflict(user.allergens, dish.allergens):
        raise HTTPException(
            status_code=400,
            detail="This dish contains an allergen from your profile"
        )


def cart_details(db, cart):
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


def distance_km(lat1, lng1, lat2, lng2):
    radius = 6371

    p1 = math.radians(lat1)
    p2 = math.radians(lat2)

    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)

    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1)
        * math.cos(p2)
        * math.sin(dl / 2) ** 2
    )

    return radius * 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )


# SEARCH RESTAURANTS
@router.get("/restaurants")
def search_restaurants(
    city: str = None,
    cuisine: str = None,
    veg: bool = None,
    min_rating: float = 0,
    max_price_band: int = None,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant).filter(
        Restaurant.is_open == True
    )

    selected_city = city or user.city

    query = query.filter(
        Restaurant.city.ilike(selected_city)
    )

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    if max_price_band:
        query = query.filter(
            Restaurant.price_band <= max_price_band
        )

    restaurants = query.all()
    results = []

    for restaurant in restaurants:
        if veg:
            veg_dish = db.query(Dish).filter(
                Dish.restaurant_id == restaurant.id,
                Dish.veg_type == "veg"
            ).first()

            if not veg_dish:
                continue

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "price_band": restaurant.price_band,
            "is_open": restaurant.is_open
        })

    return {
        "count": len(results),
        "restaurants": results
    }


# GET RESTAURANT MENU
@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).all()

    results = []

    for dish in dishes:
        try:
            check_dish_allowed(user, dish)
            allowed = True
        except HTTPException:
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
            "rating": dish.rating,
            "allowed_for_user": allowed
        })

    return {
        "restaurant": restaurant.name,
        "is_open": restaurant.is_open,
        "dishes": results
    }


# ADD ITEM TO CART
@router.post("/cart/items")
def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    if quantity < 1:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be at least 1"
        )

    dish = db.query(Dish).filter(
        Dish.id == dish_id
    ).first()

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed"
        )

    check_dish_allowed(user, dish)

    cart = get_or_create_cart(db, user.id)

    items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    for item in items:
        existing_dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if (
            existing_dish
            and existing_dish.restaurant_id != dish.restaurant_id
        ):
            raise HTTPException(
                status_code=400,
                detail="One cart can contain items from only one restaurant"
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
        "message": "Item added to cart",
        "dish_id": dish_id
    }


# VIEW CART
@router.get("/cart")
def view_cart(
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    cart = get_or_create_cart(db, user.id)

    items, total, restaurant_ids = cart_details(db, cart)

    return {
        "items": items,
        "total": total,
        "budget": user.budget,
        "within_budget": total <= user.budget
    }


# REMOVE ITEM FROM CART
@router.delete("/cart/items/{dish_id}")
def remove_from_cart(
    dish_id: str,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    cart = get_or_create_cart(db, user.id)

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Item not found in cart"
        )

    db.delete(item)
    db.commit()

    return {"message": "Item removed"}


# PREVIEW ORDER
@router.post("/orders/preview")
def preview_order(
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    cart = get_or_create_cart(db, user.id)

    items, total, restaurant_ids = cart_details(db, cart)

    if not items:
        raise HTTPException(
            status_code=400,
            detail="Cart is empty"
        )

    if len(restaurant_ids) != 1:
        raise HTTPException(
            status_code=400,
            detail="Cart must have one restaurant"
        )

    restaurant_id = next(iter(restaurant_ids))

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed"
        )

    if total > user.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Cart total ₹{total} exceeds your budget ₹{user.budget}"
        )

    if total > 2000:
        raise HTTPException(
            status_code=400,
            detail="Order exceeds ₹2,000. Please confirm this higher amount explicitly."
        )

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
        "message": "Review your cart. Explicit confirmation is required before placing the order."
    }


# PLACE ORDER
@router.post("/orders/place")
def place_order(
    confirmation_id: str,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    preview = db.query(OrderPreview).filter(
        OrderPreview.confirmation_id == confirmation_id,
        OrderPreview.user_id == user.id
    ).first()

    if not preview or preview.used:
        raise HTTPException(
            status_code=400,
            detail="Invalid or used confirmation ID"
        )

    if datetime.utcnow() > preview.expires_at:
        raise HTTPException(
            status_code=400,
            detail="Confirmation ID expired"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == preview.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is closed"
        )

    cart = get_or_create_cart(db, user.id)

    items, total, restaurant_ids = cart_details(db, cart)

    if not items or len(restaurant_ids) != 1:
        raise HTTPException(
            status_code=400,
            detail="Cart changed. Preview again."
        )

    if (
        total != preview.total_amount
        or next(iter(restaurant_ids)) != preview.restaurant_id
    ):
        raise HTTPException(
            status_code=400,
            detail="Cart changed. Preview again."
        )

    for item in db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all():

        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            raise HTTPException(
                status_code=400,
                detail="Dish no longer exists"
            )

        check_dish_allowed(user, dish)

    order = FoodOrder(
        user_id=user.id,
        restaurant_id=preview.restaurant_id,
        total_amount=total,
        status="PLACED"
    )

    db.add(order)
    db.flush()

    for item in db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all():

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
        "total": order.total_amount,
        "message": "Order placed successfully"
    }


# GET ALL USER ORDERS
@router.get("/orders")
def get_my_orders(
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    orders = (
        db.query(FoodOrder)
        .filter(FoodOrder.user_id == user.id)
        .order_by(FoodOrder.id.desc())
        .all()
    )

    results = []

    for order in orders:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id
        ).first()

        order_items = db.query(OrderItem).filter(
            OrderItem.order_id == order.id
        ).all()

        items = [
            {
                "dish_id": item.dish_id,
                "name": item.dish_name,
                "quantity": item.quantity,
                "price": item.price
            }
            for item in order_items
        ]

        results.append({
            "order_id": order.id,
            "restaurant": (
                restaurant.name if restaurant else "Unknown"
            ),
            "restaurant_id": order.restaurant_id,
            "items": items,
            "total": order.total_amount,
            "status": order.status
        })

    return {
        "count": len(results),
        "orders": results
    }


# TRACK ORDER
@router.get("/orders/{order_id}")
def track_order(
    order_id: int,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    order = db.query(FoodOrder).filter(
        FoodOrder.id == order_id,
        FoodOrder.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total_amount,
        "restaurant_id": order.restaurant_id
    }


# CANCEL ORDER
@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    order = db.query(FoodOrder).filter(
        FoodOrder.id == order_id,
        FoodOrder.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status not in ("PLACED", "ACCEPTED"):
        raise HTTPException(
            status_code=400,
            detail="This order can no longer be cancelled"
        )

    order.status = "CANCELLED"

    db.commit()

    return {
        "order_id": order.id,
        "status": order.status
    }


# SIMULATE ORDER STATUS
@router.post("/orders/{order_id}/simulate")
def simulate_order_status(
    order_id: int,
    user: User = Depends(get_user),
    db: Session = Depends(get_db)
):
    order = db.query(FoodOrder).filter(
        FoodOrder.id == order_id,
        FoodOrder.user_id == user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    statuses = [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    if order.status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Cancelled orders cannot be progressed"
        )

    if order.status == "DELIVERED":
        return {
            "order_id": order.id,
            "status": order.status,
            "message": "Order already delivered"
        }

    current_index = statuses.index(order.status)

    order.status = statuses[current_index + 1]

    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "message": "Order status updated successfully"
    }
