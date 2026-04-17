#!/usr/bin/env python3
"""
Check if migration has already been completed.
Returns 0 if migration is complete, 1 if migration is needed.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import engine
from sqlalchemy import text

def check_migration():
    """Check if migration has been completed by checking the migration_marker table."""
    try:
        with engine.connect() as conn:
            # Check if migration_marker table exists
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'migration_marker'
                );
            """))
            table_exists = result.scalar()
            
            if not table_exists:
                # Table doesn't exist, migration not done
                print("Migration marker table not found. Migration needed.")
                return 1
            
            # Check if migration is marked complete
            result = conn.execute(text("""
                SELECT migration_completed 
                FROM migration_marker 
                WHERE id = 1;
            """))
            migration_status = result.scalar()
            
            if migration_status:
                print("✓ Migration already completed.")
                return 0
            else:
                print("Migration marker found but not complete. Migration needed.")
                return 1
                
    except Exception as e:
        print(f"Error checking migration status: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(check_migration())