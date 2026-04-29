from sqlalchemy.orm import Session
from database import SessionLocal
from models import User
from core.security import get_password_hash

def seed_user():
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "test@example.com").first()
        if not user:
            new_user = User(
                email="test@example.com",
                hashed_password=get_password_hash("password123"),
                is_active=True
            )
            db.add(new_user)
            db.commit()
            print("Test user created: test@example.com / password123")
        else:
            print("Test user already exists.")
    finally:
        db.close()

if __name__ == "__main__":
    seed_user()
