import pytest

from sqlalchemy import select, func

from app.utils.db import AppDB, DatabaseNotConnectedError
from app.models.backend import User
from app.utils.encryption import hash_password


@pytest.mark.asyncio
async def test_app_db(default_user: dict):
    app_db = AppDB()

    # Should raise an error if run before initialization
    with pytest.raises(DatabaseNotConnectedError) as exc_info:
        async with app_db.get_session() as _:
            assert False # Shouldn't get here
    
    assert exc_info.type == DatabaseNotConnectedError
    assert "Run .init() first" in str(exc_info.value)

    app_db.init()
    try:
        async with app_db.get_session() as db:
            if old_user := db.scalar(select(User).where(User.email == "dbtest@example.com")):
                db.delete(old_user)
                db.commit()
            
            initial_count = db.scalar(select(func.count()).select_from(User)) 
            assert initial_count is not None
            
            # Add a user
            test_user = User(
                email="dbtest@example.com",
                username="dbtest",
                hashed_password=hash_password("testpass123")
            )
            db.add(test_user)
            db.flush()

            # Ensure they appear
            mid_count = db.scalar(select(func.count()).select_from(User))
            assert mid_count == initial_count + 1
            
            db.rollback()

            final_count = db.scalar(select(func.count()).select_from(User))
            assert final_count == initial_count

    finally:
        app_db.close()