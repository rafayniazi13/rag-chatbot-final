#!/usr/bin/env python3
"""
Setup script for RAG Q&A System
Run this once after installation to initialize the database and create your first user.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.db.database import init_db, get_db_context
from app.services.user_service import user_service
from app.core.logging import setup_logging, get_logger

setup_logging()
logger = get_logger(__name__)


def main():
    print("=" * 60)
    print("RAG Q&A System - Initial Setup")
    print("=" * 60)
    print()
    
    print("Step 1: Initializing database...")
    try:
        init_db()
        print("✓ Database initialized")
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        return 1
    
    print()
    print("Step 2: Creating your first user...")
    email = input("Enter email address: ").strip()
    
    if not email:
        print("✗ Email cannot be empty")
        return 1
    
    try:
        with get_db_context() as db:
            existing = user_service.get_user_by_email(db, email)
            if existing:
                print(f"✗ User with email {email} already exists")
                return 1
            
            user, api_key = user_service.create_user(db, email)
            
            print()
            print("✓ User created successfully!")
            print()
            print("=" * 60)
            print("IMPORTANT: Save these credentials")
            print("=" * 60)
            print(f"User ID:  {user.id}")
            print(f"Email:    {user.email}")
            print(f"API Key:  {api_key}")
            print()
            print("⚠️  The API key will NOT be shown again!")
            print()
            print("=" * 60)
            print()
            print("Next steps:")
            print("1. Save your API key in a secure location")
            print("2. Start the server: uvicorn app.main:app --reload")
            print("3. Test the API:")
            print(f"   curl -H 'X-API-Key: {api_key}' http://localhost:8000/api/stats")
            print()
            
    except Exception as e:
        print(f"✗ User creation failed: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
