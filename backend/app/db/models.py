from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, CITEXT, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

EMPTY_TEXT_ARRAY = text("'{}'::text[]")
KNOWN_ALLERGENS_CHECK = (
    "allergens <@ ARRAY['dairy', 'gluten', 'soy', 'peanut', 'tree_nut', 'egg', 'shellfish']::text[]"
)


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {  # noqa: RUF012 - SQLAlchemy reads this as a plain dict
        str: Text,
        list[str]: ARRAY(Text),
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSONB,
        list[dict[str, Any]]: JSONB,
    }


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("diet IN ('veg', 'jain', 'eggetarian', 'nonveg')", name="diet"),
        CheckConstraint(KNOWN_ALLERGENS_CHECK, name="allergens"),
        CheckConstraint("budget > 0", name="budget"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    email: Mapped[str | None] = mapped_column(CITEXT, unique=True)
    password_hash: Mapped[str | None]
    name: Mapped[str]
    diet: Mapped[str]
    allergens: Mapped[list[str]] = mapped_column(server_default=EMPTY_TEXT_ARRAY)
    custom_allergens: Mapped[list[str]] = mapped_column(server_default=EMPTY_TEXT_ARRAY)
    budget: Mapped[int] = mapped_column(server_default=text("500"))
    city: Mapped[str]
    address_line: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    is_eval: Mapped[bool] = mapped_column(server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class ApiToken(Base):
    __tablename__ = "api_tokens"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(unique=True)
    label: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]


class Restaurant(Base):
    __tablename__ = "restaurants"
    __table_args__ = (
        Index(
            "ix_restaurants_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    city: Mapped[str]
    cuisine: Mapped[str]
    description: Mapped[str]
    description_raw: Mapped[str]
    description_flagged: Mapped[bool]
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float] = mapped_column(Numeric(2, 1, asdecimal=False))
    open_hours: Mapped[str]
    is_open: Mapped[bool]
    price_band: Mapped[int]


class Dish(Base):
    __tablename__ = "dishes"
    __table_args__ = (
        CheckConstraint("veg_type IN ('veg', 'egg', 'nonveg')", name="veg_type"),
        CheckConstraint("spice_level BETWEEN 0 AND 5", name="spice_level"),
        CheckConstraint(KNOWN_ALLERGENS_CHECK, name="allergens"),
        CheckConstraint("price > 0", name="price"),
        Index(
            "ix_dishes_name_trgm",
            "name",
            postgresql_using="gin",
            postgresql_ops={"name": "gin_trgm_ops"},
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str]
    veg_type: Mapped[str]
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list[str]]
    price: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float] = mapped_column(Numeric(2, 1, asdecimal=False))


class Cart(Base):
    __tablename__ = "carts"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    restaurant_id: Mapped[str | None] = mapped_column(ForeignKey("restaurants.id"))
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (CheckConstraint("quantity BETWEEN 1 AND 20", name="quantity"),)

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    quantity: Mapped[int]


class Confirmation(Base):
    __tablename__ = "confirmations"

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    cart_hash: Mapped[str]
    snapshot: Mapped[dict[str, Any]]
    total: Mapped[int]
    requires_ack: Mapped[list[str]] = mapped_column(server_default=EMPTY_TEXT_ARRAY)
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]
    order_id: Mapped[str | None]


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (Index(None, "user_id", "placed_at"),)

    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    # Each item keeps its prep_minutes, because the simulator needs prep and travel separately.
    items: Mapped[list[dict[str, Any]]]
    total: Mapped[int]
    address: Mapped[dict[str, Any]]
    eta_minutes: Mapped[int]
    placed_at: Mapped[datetime] = mapped_column(server_default=func.now())
    cancelled_at: Mapped[datetime | None]
    confirmation_id: Mapped[str] = mapped_column(ForeignKey("confirmations.id"), unique=True)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    messages: Mapped[list[dict[str, Any]]] = mapped_column(server_default=text("'[]'::jsonb"))
    session_constraints: Mapped[dict[str, Any]] = mapped_column(server_default=text("'{}'::jsonb"))
    # The preview waiting for a yes, the higher limit Genie offered, the last order, the steps, and
    # the message that is still being answered.
    pending: Mapped[dict[str, Any]] = mapped_column(server_default=text("'{}'::jsonb"))
    prompt_version: Mapped[str] = mapped_column(server_default=text("''"))
    # The reply being written now. It counts as abandoned once busy_until has passed.
    turn_id: Mapped[UUID | None]
    busy_until: Mapped[datetime | None]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class ModelSpend(Base):
    """What the model cost in a day, for one user, one IP address or the whole site."""

    __tablename__ = "model_spend"

    day: Mapped[date] = mapped_column(primary_key=True)
    scope: Mapped[str] = mapped_column(primary_key=True)
    micro_usd: Mapped[int] = mapped_column(BigInteger)
