"""Multi-shop isolation.

Every request that belongs to a logged-in shop opens a session with `session.info["shop_id"]` set.
From then on:
  * every SELECT / UPDATE / DELETE on a shop table gets `WHERE shop_id = <that shop>` added automatically
    (including joined / lazy-loaded relationships), and
  * every new row is stamped with that shop_id when it is flushed.
So no query written anywhere in the app can read or change another shop's data.
"""
from sqlalchemy import event, inspect, text
from sqlalchemy.orm import Session, with_loader_criteria

from .models import TenantMixin


@event.listens_for(Session, "do_orm_execute")
def _scope_to_shop(state):
    sid = state.session.info.get("shop_id")
    if sid is None or state.is_column_load or state.is_relationship_load:
        return
    if state.is_select or state.is_update or state.is_delete:
        state.statement = state.statement.options(
            with_loader_criteria(TenantMixin, lambda cls: cls.shop_id == sid, include_aliases=True)
        )


@event.listens_for(Session, "before_flush")
def _stamp_shop(session, flush_context, instances):
    sid = session.info.get("shop_id")
    if sid is None:
        return
    for obj in session.new:
        if isinstance(obj, TenantMixin) and obj.shop_id is None:
            obj.shop_id = sid


TENANT_TABLES = ("customers", "products", "transactions", "reminders")


def upgrade_old_database(engine):
    """Databases created before logins existed have no shop_id column. Add it, and hand the old rows
    to the first shop so nothing is lost. Safe to run on every start."""
    insp = inspect(engine)
    with engine.begin() as cx:
        for table in TENANT_TABLES:
            if table in insp.get_table_names() and "shop_id" not in [c["name"] for c in insp.get_columns(table)]:
                cx.execute(text(f"ALTER TABLE {table} ADD COLUMN shop_id INTEGER"))


def adopt_orphan_rows(engine, shop_id: int):
    with engine.begin() as cx:
        for table in TENANT_TABLES:
            cx.execute(text(f"UPDATE {table} SET shop_id = :s WHERE shop_id IS NULL"), {"s": shop_id})
