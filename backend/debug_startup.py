#!/usr/bin/env python3
"""
Debug database initialization
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from database import init_db, engine
import models

print("=" * 80)
print("🔍 Debugging Database Initialization")
print("=" * 80)

try:
    print("\n[1] Testing database connection...")
    from sqlalchemy import text
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        print("✅ Database connection successful")
    
    print("\n[2] Initializing database...")
    init_db()
    print("✅ Database initialization successful")
    
    print("\n[3] Checking if admin user exists...")
    from sqlalchemy.orm import Session
    db = Session(engine)
    admin_users = db.query(models.User).filter(models.User.role == "admin").all()
    
    if admin_users:
        print(f"✅ Found {len(admin_users)} admin user(s):")
        for user in admin_users:
            print(f"   - {user.email} (ID: {user.id}, Status: {user.status})")
    else:
        print("⚠️  No admin users found")
    
    db.close()
    
    print("\n" + "=" * 80)
    print("✅ All checks passed!")
    print("=" * 80)
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
    print("\n" + "=" * 80)
    print("❌ Initialization failed")
    print("=" * 80)