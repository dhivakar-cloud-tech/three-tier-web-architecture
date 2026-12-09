import os
import json
import time
import random
import urllib.request
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database import init_db, check_db_health, get_db, Product, Order
from backend.s3_helper import get_image_url, S3_BUCKET_NAME

APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
IMAGES_DIR = BASE_DIR / "images"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="CloudKart API", version=APP_VERSION, lifespan=lifespan)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
if IMAGES_DIR.exists():
    app.mount("/local-images", StaticFiles(directory=str(IMAGES_DIR)), name="local-images")


class OrderCreate(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1, le=20)


class OrderStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Processing|Shipped|Delivered|Cancelled)$")


def _get_ecs_metadata() -> dict:
    """Reads ECS Fargate Task Metadata V4 when running on AWS; falls back cleanly locally."""
    uri = os.getenv("ECS_CONTAINER_METADATA_URI_V4")
    if not uri:
        return {"az": "local-dev", "task_id": "local-uvicorn", "environment": "Local Laptop"}
    try:
        with urllib.request.urlopen(f"{uri}/task", timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            task_arn = data.get("TaskARN", "unknown")
            task_id = task_arn.split("/")[-1][:10]
            az = data.get("AvailabilityZone", "unknown-az")
            return {"az": az, "task_id": f"fargate-{task_id}", "environment": "AWS ECS Fargate"}
    except Exception:
        return {"az": "aws-unknown", "task_id": "fargate-task", "environment": "AWS ECS Fargate"}


@app.get("/")
def serve_home():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/api/health")
def health_check():
    db_ok = check_db_health()
    if not db_ok:
        raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status": "healthy", "database": "Connected"}


@app.get("/api/info")
def runtime_info():
    meta = _get_ecs_metadata()
    db_ok = check_db_health()
    return {
        "app_version": APP_VERSION,
        "availability_zone": meta["az"],
        "ecs_task": meta["task_id"],
        "environment": meta["environment"],
        "database_status": "Connected" if db_ok else "Disconnected",
        "image_delivery": "S3 Pre-Signed URL" if S3_BUCKET_NAME else "Local Static Fallback",
    }


@app.get("/api/products")
def list_products(q: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Product)
    if q:
        like_term = f"%{q.strip()}%"
        query = query.filter(Product.name.ilike(like_term) | Product.category.ilike(like_term))
    products = query.order_by(Product.id.asc()).all()
    results = []
    for p in products:
        img = get_image_url(p.image_key)
        results.append({
            "id": p.id,
            "name": p.name,
            "category": p.category,
            "description": p.description,
            "price": p.price,
            "stock_qty": p.stock_qty,
            "rating": p.rating,
            "image_url": img["url"],
            "image_source": img["source"],
        })
    return results


@app.get("/api/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    img = get_image_url(p.image_key)
    return {
        "id": p.id,
        "name": p.name,
        "category": p.category,
        "description": p.description,
        "price": p.price,
        "stock_qty": p.stock_qty,
        "rating": p.rating,
        "image_url": img["url"],
        "image_source": img["source"],
    }


@app.post("/api/orders", status_code=201)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if product.stock_qty < payload.quantity:
        raise HTTPException(status_code=400, detail="Insufficient stock")

    product.stock_qty -= payload.quantity
    order_code = f"ORD-{random.randint(1000, 9999)}"
    while db.query(Order).filter(Order.order_code == order_code).first():
        order_code = f"ORD-{random.randint(1000, 9999)}"

    order = Order(
        order_code=order_code,
        product_id=product.id,
        quantity=payload.quantity,
        total_price=round(product.price * payload.quantity, 2),
        status="Processing",
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    img = get_image_url(product.image_key)
    return {
        "id": order.id,
        "order_code": order.order_code,
        "product_id": product.id,
        "product_name": product.name,
        "image_url": img["url"],
        "quantity": order.quantity,
        "total_price": order.total_price,
        "status": order.status,
        "created_at": order.created_at.isoformat(),
    }


@app.get("/api/orders")
def list_orders(status: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Order).order_by(Order.created_at.desc())
    if status and status != "All":
        query = query.filter(Order.status == status)
    orders = query.all()
    results = []
    for o in orders:
        img = get_image_url(o.product.image_key)
        results.append({
            "id": o.id,
            "order_code": o.order_code,
            "product_id": o.product_id,
            "product_name": o.product.name,
            "image_url": img["url"],
            "quantity": o.quantity,
            "total_price": o.total_price,
            "status": o.status,
            "created_at": o.created_at.isoformat(),
        })
    return results


@app.patch("/api/orders/{order_id}")
def update_order_status(order_id: int, payload: OrderStatusUpdate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if payload.status == "Cancelled" and order.status != "Cancelled":
        order.product.stock_qty += order.quantity
    order.status = payload.status
    db.commit()
    db.refresh(order)
    return {"id": order.id, "order_code": order.order_code, "status": order.status}


@app.get("/api/stress")
def cpu_stress(seconds: int = Query(default=5, ge=1, le=20)):
    """Optional endpoint for testing ECS Auto Scaling & CloudWatch alarms."""
    end_time = time.time() + seconds
    x = 0
    while time.time() < end_time:
        x += 1
    return {"message": f"Completed {seconds}s CPU stress loop", "iterations": x}
