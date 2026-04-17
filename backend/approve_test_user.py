from database import SessionLocal
from models import User

def approve_user(email: str):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            print(f"User not found: {email}")
            return 1
        print(f"Current status for {email}: {user.status}")
        user.status = "approved"
        db.commit()
        print(f"Updated status for {email} -> approved")
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 2
    finally:
        db.close()

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print("Usage: python approve_test_user.py <email>")
        sys.exit(1)
    email = sys.argv[1]
    sys.exit(approve_user(email))
