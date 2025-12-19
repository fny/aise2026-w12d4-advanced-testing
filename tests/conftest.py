"""Pytest fixtures for all test files."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from api.main import app
from api import database
from api.database import Base, Order, OrderItem, ItemStatus

# Get the actual get_db function that the app uses
get_db = database.get_db

# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def db_engine():
    """Create test database engine."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create test database session."""
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=db_engine
    )
    session = TestingSessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="function")
def client(db_engine, db_session):
    """Create test client with database override."""
    # Ensure tables exist in test database
    Base.metadata.create_all(bind=db_engine)

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def sample_order(db_session: Session):
    """Create a sample order with items for testing."""
    order = Order()
    db_session.add(order)
    db_session.flush()

    items = [
        OrderItem(order_id=order.id, item_name="Burger", status=ItemStatus.RECEIVED),
        OrderItem(order_id=order.id, item_name="Fries", status=ItemStatus.RECEIVED),
        OrderItem(order_id=order.id, item_name="Coke", status=ItemStatus.RECEIVED),
    ]
    db_session.add_all(items)
    db_session.commit()
    db_session.refresh(order)

    return order


@pytest.fixture(autouse=True, scope="function")
def reset_database(request):
    """Automatically reset database before each test."""
    # Only run for tests that use db_session or client
    if "db_session" in request.fixturenames or "client" in request.fixturenames:
        # Get db_session (will trigger db_engine creation if using client)
        if "db_session" in request.fixturenames:
            db_session = request.getfixturevalue("db_session")
        elif "client" in request.fixturenames:
            # Client depends on db_session, so we need to get it
            db_session = request.getfixturevalue("db_session")

        # Clean up any existing data
        try:
            db_session.query(OrderItem).delete()
            db_session.query(Order).delete()
            db_session.commit()
        except Exception:
            db_session.rollback()

        yield

        # Clean up after test
        try:
            db_session.query(OrderItem).delete()
            db_session.query(Order).delete()
            db_session.commit()
        except Exception:
            db_session.rollback()
    else:
        yield
