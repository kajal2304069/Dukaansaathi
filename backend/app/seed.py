"""Realistic demo data for a small kirana shop. Runs only when the database is empty."""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import Customer, Product, Reminder, Transaction
from .timeutil import from_ist, ist_now, utcnow

CUSTOMERS = [
    ("Ramesh", "9876543210"),
    ("Sita", "9876501234"),
    ("Mohan Lal", "9811122233"),
    ("Geeta Devi", "9822233344"),
    ("Abdul", "9833344455"),
    ("Sunita", "9844455566"),
    ("Rakesh", "9855566677"),
]

# name, name_hi, aliases, unit, stock, low threshold, price per unit
PRODUCTS = [
    ("Chawal", "चावल", "rice,chaval,chawal,चावल", "kg", 8, 15, 60),
    ("Atta", "आटा", "flour,ata,aata,atta,आटा", "kg", 32, 15, 42),
    ("Cheeni", "चीनी", "sugar,chini,cheeni,चीनी", "kg", 4, 10, 48),
    ("Doodh", "दूध", "milk,dudh,doodh,दूध", "litre", 12, 8, 56),
    ("Tel", "तेल", "oil,tel,sarson tel,तेल", "litre", 6, 5, 160),
    ("Dal", "दाल", "daal,dal,toor dal,दाल", "kg", 18, 8, 130),
    ("Namak", "नमक", "salt,namak,नमक", "kg", 20, 5, 22),
    ("Chai Patti", "चाय पत्ती", "tea,chai patti,chaipatti,chai,चाय पत्ती", "packet", 3, 8, 110),
    ("Biscuit", "बिस्कुट", "biscuit,biscuits,parle,बिस्कुट", "packet", 36, 10, 10),
    ("Sabun", "साबुन", "soap,sabun,साबुन", "piece", 14, 6, 35),
    ("Maggi", "मैगी", "maggi,noodles,मैगी", "packet", 40, 12, 14),
]


def seed(db: Session):
    if db.query(Customer).count() or db.query(Product).count():
        return
    rnd = random.Random(7)
    now_ist = ist_now()

    cust = {}
    for name, phone in CUSTOMERS:
        c = Customer(name=name, phone=phone)
        db.add(c)
        cust[name] = c
    prods = {}
    for name, name_hi, aliases, unit, stock, thr, price in PRODUCTS:
        p = Product(name=name, name_hi=name_hi, aliases=aliases, unit=unit, stock=stock, low_stock_threshold=thr, price=price)
        db.add(p)
        prods[name] = p
    db.flush()

    def when(days_ago: int, hour: int, minute: int = 0) -> datetime:
        d = (now_ist - timedelta(days=days_ago)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        return from_ist(d)

    def add(type_, amount, customer=None, product=None, qty=None, note=None, at=None, delta=0):
        db.add(Transaction(
            type=type_, amount=amount, customer_id=cust[customer].id if customer else None,
            product_id=prods[product].id if product else None, quantity=qty, stock_delta=delta,
            note=note, source="manual", created_at=at or utcnow(),
        ))

    # --- udhaar ledger: balances come out as Ramesh 700, Sita 650, Mohan 450, Geeta 500, Abdul 300
    add("udhaar", 1200, "Ramesh", note="Mahine ka saaman", at=when(8, 11, 20))
    add("repayment", 500, "Ramesh", at=when(5, 18, 5))
    add("udhaar", 900, "Sita", note="Raashan", at=when(6, 10, 40))
    add("repayment", 250, "Sita", at=when(3, 17, 30))
    add("udhaar", 450, "Mohan Lal", note="Atta, dal", at=when(2, 12, 10))
    add("udhaar", 1500, "Geeta Devi", note="Shaadi ka saaman", at=when(7, 15, 0))
    add("repayment", 1000, "Geeta Devi", at=when(4, 16, 45))
    add("udhaar", 300, "Abdul", note="Doodh, chai", at=when(1, 9, 30))
    add("udhaar", 200, "Sunita", at=when(9, 13, 0))
    add("repayment", 200, "Sunita", at=when(6, 14, 15))
    add("udhaar", 400, "Rakesh", note="Chai, biscuit", at=when(3, 19, 0))

    # --- cash sales for the last 7 days
    for days_ago in range(6, 0, -1):
        for _ in range(rnd.randint(6, 10)):
            add("sale", rnd.choice([40, 60, 85, 120, 150, 210, 260, 340, 480, 620]), at=when(days_ago, rnd.randint(8, 21), rnd.randint(0, 59)))
    # today: a few sales earlier in the day
    start_today = now_ist.replace(hour=7, minute=30, second=0, microsecond=0)
    window = max(int((now_ist - start_today).total_seconds() // 60) - 10, 20)
    for _ in range(5):
        add("sale", rnd.choice([30, 55, 90, 140, 220, 380, 450]), at=from_ist(start_today + timedelta(minutes=rnd.randint(0, window))))
    add("repayment", 150, "Rakesh", at=from_ist(start_today + timedelta(minutes=min(window, 45))))

    # --- expenses
    add("expense", 800, note="Bijli bill", at=when(5, 11, 0))
    add("expense", 350, note="Chai nashta", at=when(2, 10, 0))
    add("expense", 1200, note="Dukaan ka kiraya (part)", at=when(3, 9, 15))

    # --- stock history
    add("stock_in", 0, product="Atta", qty=25, note="Naya maal", at=when(4, 9, 0), delta=25)
    add("stock_in", 0, product="Biscuit", qty=24, note="Naya maal", at=when(3, 9, 30), delta=24)

    # --- reminders
    tomorrow9 = from_ist((now_ist + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0))
    db.add(Reminder(text="Doodh mangwana", due_at=tomorrow9))
    db.add(Reminder(text="Ramesh se udhaar maangna", due_at=from_ist((now_ist + timedelta(days=2)).replace(hour=18, minute=0, second=0, microsecond=0))))
    db.add(Reminder(text="Cheeni aur chai patti ka order dena", due_at=from_ist((now_ist + timedelta(hours=20)))))
    db.commit()
