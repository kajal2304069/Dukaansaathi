from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import declared_attr, relationship

from .db import Base
from .timeutil import utcnow


class Shop(Base):
    """One row per kirana store. Each store logs in and only ever sees its own rows."""

    __tablename__ = "shops"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    owner_name = Column(String(120))
    login_id = Column(String(60), nullable=False, unique=True, index=True)  # phone number or username
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utcnow)


class TenantMixin:
    """Every table that holds shop data carries shop_id. tenancy.py filters and stamps it automatically."""

    @declared_attr
    def shop_id(cls):
        return Column(Integer, ForeignKey("shops.id"), index=True)


class Customer(TenantMixin, Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    phone = Column(String(24))
    created_at = Column(DateTime, default=utcnow)


class Product(TenantMixin, Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    name_hi = Column(String(120))
    aliases = Column(Text, default="")  # comma separated spoken names
    unit = Column(String(20), default="kg")
    stock = Column(Float, default=0)
    low_stock_threshold = Column(Float, default=5)
    price = Column(Float, default=0)
    created_at = Column(DateTime, default=utcnow)


class Transaction(TenantMixin, Base):
    """One row per thing that happened. Balances are always *derived* from these rows,
    so adding / editing / deleting a transaction can never leave a balance out of sync."""

    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    # sale | udhaar | repayment | expense | stock_in | stock_out
    type = Column(String(20), nullable=False, index=True)
    amount = Column(Float, default=0)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    quantity = Column(Float)
    stock_delta = Column(Float, default=0)  # exact stock effect, so it can be reversed precisely
    note = Column(String(255))
    source = Column(String(20), default="manual")  # voice | manual
    raw_text = Column(Text)
    created_at = Column(DateTime, default=utcnow, index=True)

    customer = relationship("Customer", lazy="joined")
    product = relationship("Product", lazy="joined")


class Reminder(TenantMixin, Base):
    __tablename__ = "reminders"
    id = Column(Integer, primary_key=True)
    text = Column(String(255), nullable=False)
    due_at = Column(DateTime)
    done = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
