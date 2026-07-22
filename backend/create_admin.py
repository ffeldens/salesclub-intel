"""CLI script to create the initial admin user."""

import sys
from app.database import SessionLocal, engine, Base
from app.models.models import User
from app.auth import hash_password


def main():
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)

    if len(sys.argv) < 4:
        print("Usage: python create_admin.py <email> <password> <full_name>")
        print("Example: python create_admin.py felipe.feldens@salesclube.com.br senha123 'Felipe Feldens'")
        sys.exit(1)

    email = sys.argv[1]
    password = sys.argv[2]
    name = " ".join(sys.argv[3:])

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print(f"⚠️  User {email} already exists")
            sys.exit(0)

        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=name,
            is_superadmin=True,
        )
        db.add(user)
        db.commit()
        print(f"✅ Admin user created: {email} ({name})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
