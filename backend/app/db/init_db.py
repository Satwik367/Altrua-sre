from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User

# Default accounts created on a fresh database (change the passwords after first login).
DEFAULT_USERS = [
    ("admin@altrua.local", "Enterprise Admin", "admin123", "admin"),
    ("operator@altrua.local", "Ops Team", "ops123", "operator"),
    ("viewer@altrua.local", "Read-Only Viewer", "view123", "viewer"),
]


def init_db(db: Session):
    for email, full_name, password, role in DEFAULT_USERS:
        # An account from an older database (…@aether.local) counts as the same account.
        legacy = email.replace("@altrua.local", "@aether.local")
        exists = db.query(User).filter(User.email.in_([email, legacy])).first()
        if not exists:
            db.add(User(email=email, full_name=full_name, hashed_password=get_password_hash(password), role=role, is_active=True))
    db.commit()


def upgrade_schema(engine, base) -> list[str]:
    """Add columns that exist in the models but not yet in an older database file.

    SQLite's create_all() never alters an existing table, so a database created
    by an earlier version would otherwise miss the new incident columns.
    """
    added: list[str] = []
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table in base.metadata.sorted_tables:
            if not inspector.has_table(table.name):
                continue
            existing = {column["name"] for column in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name not in existing:
                    column_type = column.type.compile(dialect=engine.dialect)
                    connection.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {column_type}'))
                    added.append(f"{table.name}.{column.name}")
    return added
