from sqlalchemy import Column, Table, Uuid

from app.database.base import Base

# Supabase keeps its logged-in users in auth.users. This line lets our tables link to them.
# Supabase manages that table, so our migrations skip it (see alembic/env.py).
auth_users = Table(
    "users", Base.metadata, Column("id", Uuid, primary_key=True), schema="auth"
)
