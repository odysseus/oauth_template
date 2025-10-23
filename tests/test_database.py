import pytest
from sqlalchemy import select, text
from sqlalchemy.sql import func
from datetime import datetime

from app.models.backend import User
from app.utils.encryption import hash_password
from app.utils.db import get_db


def test_database_connection(client):
    """Test that the database connection is working and can execute queries"""
    session_factory = client.app.dependency_overrides[get_db]
    with next(session_factory()) as session:
        result = session.execute(text("SELECT 1")).scalar()
        assert result == 1


def test_create_and_query_user(client):
    """Test direct database operations for creating and querying users"""
    session_factory = client.app.dependency_overrides[get_db]
    with next(session_factory()) as session:
        # Create a new user directly in the database
        test_user = User(
            email="dbtest@example.com",
            username="dbtest",
            hashed_password=hash_password("testpass123")
        )
        session.add(test_user)
        session.commit()
        session.refresh(test_user)

        # Verify the user was created with an ID
        assert test_user.id is not None
        
        # Query the user by email
        queried_user = session.scalar(select(User).where(User.email == "dbtest@example.com"))
        assert queried_user is not None
        assert queried_user.username == "dbtest"
        assert queried_user.email == "dbtest@example.com"

        # Test created_at timestamp
        assert isinstance(queried_user.created_at, datetime)
        # SQLite timestamps are naive (no timezone)
        assert queried_user.created_at is not None


def test_transaction_rollback(client):
    """Test transaction management and rollback functionality"""
    session_factory = client.app.dependency_overrides[get_db]
    with next(session_factory()) as db:
        try:
            # Start a transaction
            if initial_count := db.scalar(select(func.count()).select_from(User)):

                # Create a user
                test_user = User(
                    email="rollback@example.com",
                    username="rollback",
                    hashed_password=hash_password("testpass123")
                )
                db.add(test_user)
                
                # Verify user appears in transaction
                mid_count = db.scalar(select(func.count()).select_from(User))
                assert mid_count == initial_count + 1

                # Rollback the transaction
                db.rollback()

                # Verify user was not committed
                final_count = db.scalar(select(func.count()).select_from(User))
                assert final_count == initial_count

        finally:
            db.close()

def test_unique_constraint(client):
    """Test that database constraints are working"""
    session_factory = client.app.dependency_overrides[get_db]
    with next(session_factory()) as db:
        try:
            # Create initial user
            user1 = User(
                email="unique@example.com",
                username="unique1",
                hashed_password=hash_password("testpass123")
            )
            db.add(user1)
            db.commit()

            # Try to create user with same email
            user2 = User(
                email="unique@example.com",  # Same email
                username="unique2",
                hashed_password=hash_password("testpass123")
            )
            db.add(user2)
            
            # This should raise an IntegrityError due to unique constraint on email
            from sqlalchemy.exc import IntegrityError
            try:
                db.commit()
                assert False, "Should have raised IntegrityError"
            except IntegrityError:
                db.rollback()
                pass  # This is expected

        finally:
            db.close()

def test_bulk_operations(client):
    """Test bulk insert and query operations"""
    session_factory = client.app.dependency_overrides[get_db]
    with next(session_factory()) as db:
        try:
            # Create multiple users
            users = [
                User(
                    email=f"bulk{i}@example.com",
                    username=f"bulk{i}",
                    hashed_password=hash_password("testpass123")
                )
                for i in range(5)
            ]
            
            # Bulk insert
            db.add_all(users)
            db.commit()

            # Verify all users were created
            count = db.scalar(
                select(func.count())
                .select_from(User)
                .where(User.email.like("bulk%"))
            )
            assert count == 5

            # Test bulk query
            bulk_users = db.scalars(
                select(User)
                .where(User.email.like("bulk%"))
                .order_by(User.email)
            ).all()
            assert len(bulk_users) == 5
            assert all(user.username.startswith("bulk") for user in bulk_users)

        finally:
            db.close()