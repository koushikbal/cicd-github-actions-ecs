import os
import time

from fastapi import FastAPI, HTTPException

START_TIME = time.time()

app = FastAPI(title="orders-api", version=os.getenv("APP_VERSION", "dev"))

# Tiny in-memory store so the API has something real to test.
ORDERS: dict[int, dict] = {}


@app.get("/")
def root():
    return {"service": "orders-api", "version": os.getenv("APP_VERSION", "dev")}


@app.get("/health")
def health():
    # The load balancer and the deploy pipeline both hit this endpoint.
    return {"status": "ok", "uptime_seconds": round(time.time() - START_TIME, 1)}


@app.post("/orders", status_code=201)
def create_order(order: dict):
    order_id = len(ORDERS) + 1
    ORDERS[order_id] = {"id": order_id, **order}
    return ORDERS[order_id]


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    if order_id not in ORDERS:
        raise HTTPException(status_code=404, detail="order not found")
    return ORDERS[order_id]
