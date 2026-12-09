import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cloudkart_local.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(80), nullable=False)
    description = Column(String(400), nullable=False)
    price = Column(Float, nullable=False)
    stock_qty = Column(Integer, nullable=False, default=10)
    rating = Column(Float, nullable=False, default=4.5)
    image_key = Column(String(200), nullable=False)  # S3 object key, e.g. images/headphones.png


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_code = Column(String(32), unique=True, index=True, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    total_price = Column(Float, nullable=False)
    status = Column(String(32), nullable=False, default="Processing")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    product = relationship("Product")


SEED_PRODUCTS = [
    {
        "name": "Wireless Noise-Cancelling Headphones",
        "category": "Audio",
        "description": "Active Noise Cancellation, 40-hour battery life, Bluetooth 5.3, and USB-C fast charging.",
        "price": 2499.0,
        "stock_qty": 18,
        "rating": 4.6,
        "image_key": "images/headphones.png",
    },
    {
        "name": "Mechanical Gaming Keyboard (Red Switches)",
        "category": "Peripherals",
        "description": "Hot-swappable tactile red switches, compact TKL aluminum frame, and per-key RGB backlighting.",
        "price": 3299.0,
        "stock_qty": 14,
        "rating": 4.7,
        "image_key": "images/keyboard.png",
    },
    {
        "name": "Ergonomic Wireless Mouse",
        "category": "Peripherals",
        "description": "Dual-mode 2.4GHz and Bluetooth connectivity, silent clicks, and 4000 DPI precision sensor.",
        "price": 1199.0,
        "stock_qty": 32,
        "rating": 4.4,
        "image_key": "images/mouse.png",
    },
    {
        "name": "27-inch 4K IPS Monitor",
        "category": "Displays",
        "description": "Ultra-sharp 3840x2160 IPS panel with 99% sRGB coverage, USB-C power delivery, and slim bezels.",
        "price": 18999.0,
        "stock_qty": 7,
        "rating": 4.8,
        "image_key": "images/monitor.png",
    },
    {
        "name": "USB-C 7-in-1 Multiport Hub",
        "category": "Accessories",
        "description": "4K HDMI output, 100W PD pass-through, 3x USB 3.0 ports, and SD/microSD card reader.",
        "price": 1499.0,
        "stock_qty": 25,
        "rating": 4.4,
        "image_key": "images/hub.png",
    },
    {
        "name": "Aluminum Adjustable Laptop Stand",
        "category": "Accessories",
        "description": "Foldable anodized aluminum riser with 6 height angles and open airflow cooling.",
        "price": 999.0,
        "stock_qty": 41,
        "rating": 4.6,
        "image_key": "images/stand.png",
    },
    {
        "name": "1TB Portable NVMe SSD (USB 3.2)",
        "category": "Storage",
        "description": "Up to 1050 MB/s read speed in a rugged IP55 water- and dust-resistant enclosure.",
        "price": 6499.0,
        "stock_qty": 12,
        "rating": 4.9,
        "image_key": "images/ssd.png",
    },
    {
        "name": "Smart Fitness Watch (AMOLED)",
        "category": "Wearables",
        "description": "Always-on AMOLED display, heart-rate and SpO2 tracking, GPS, and 10-day battery life.",
        "price": 4199.0,
        "stock_qty": 19,
        "rating": 4.3,
        "image_key": "images/watch.png",
    },
]


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Product).count() == 0:
            for item in SEED_PRODUCTS:
                db.add(Product(**item))
            db.commit()
    finally:
        db.close()


def check_db_health() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
