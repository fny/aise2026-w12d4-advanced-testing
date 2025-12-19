"""Database models and session management for order management system."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker, Session
from datetime import datetime
from typing import Generator
import enum

Base = declarative_base()


class ItemStatus(str, enum.Enum):
    """Order item status enum."""
    RECEIVED = "received"
    COOKING = "cooking"
    READY = "ready"
    SERVED = "served"


class Order(Base):
    """Order database model."""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationship to items with cascade delete
    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


class OrderItem(Base):
    """Order item database model."""
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    item_name = Column(String(200), nullable=False)
    status = Column(Enum(ItemStatus), default=ItemStatus.RECEIVED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationship to order
    order = relationship("Order", back_populates="items")


class Database:
    """Database manager for SQLite."""

    def __init__(self, database_url: str = "sqlite:///./orders.db"):
        """Initialize database connection."""
        self.engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False}  # Needed for SQLite
        )
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

    def create_tables(self):
        """Create all tables."""
        Base.metadata.create_all(bind=self.engine)

    def drop_tables(self):
        """Drop all tables (for testing)."""
        Base.metadata.drop_all(bind=self.engine)

    def get_session(self) -> Generator[Session, None, None]:
        """Get database session with automatic cleanup."""
        session = self.SessionLocal()
        try:
            yield session
        finally:
            session.close()


# Global database instance
database = Database()
database.create_tables()


def get_db() -> Generator[Session, None, None]:
    """Dependency for FastAPI routes."""
    yield from database.get_session()
