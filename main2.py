from fastapi import FastAPI, Body, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import mysql.connector
import math
import logging

# ---------------- CONFIG ----------------

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "wifi_db"
}

MAX_APS_USED = 5

logging.basicConfig(level=logging.INFO)

# ---------------- MODELES ----------------

class AccessPoint(BaseModel):
    mac: str
    rssi: int

class GeoRequest(BaseModel):
    aps: List[AccessPoint]

# ---------------- APP ----------------

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# ---------------- UTILS ----------------

def rssi_to_weight(rssi: int) -> float:
    """Convert RSSI en poids (plus stable que puissance brute)"""
    return max(1.0, 100.0 + rssi)

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

# ---------------- ENDPOINTS ----------------

@app.post("/geolocate")
async def geolocate(data: GeoRequest = Body(...)):
    if not data.aps:
        raise HTTPException(status_code=400, detail="Aucun point WiFi")

    macs = [ap.mac.lower() for ap in data.aps]

    query = f"""
        SELECT mac, latitude, longitude
        FROM wifi_discovery2
        WHERE mac IN ({','.join(['%s'] * len(macs))})
    """

    try:
        db = get_db()
        cursor = db.cursor(dictionary=True, buffered=True)
        cursor.execute(query, macs)
        rows = cursor.fetchall()
    except Exception as e:
        logging.error("Erreur DB", exc_info=True)
        raise HTTPException(status_code=500, detail="Erreur base de données")
    finally:
        if db.is_connected():
            db.close()

    ap_map = {row["mac"]: row for row in rows}

    points = []
    for ap in data.aps:
        mac = ap.mac.lower()
        if mac not in ap_map:
            continue

        weight = rssi_to_weight(ap.rssi)
        points.append({
            "lat": float(ap_map[mac]["latitude"]),
            "lon": float(ap_map[mac]["longitude"]),
            "weight": weight
        })

    if not points:
        return {"status": "error", "message": "Points inconnus"}

    # Garde les meilleurs points
    points.sort(key=lambda x: x["weight"], reverse=True)
    points = points[:MAX_APS_USED]

    tw = sum(p["weight"] for p in points)
    lat = sum(p["lat"] * p["weight"] for p in points) / tw
    lon = sum(p["lon"] * p["weight"] for p in points) / tw

    # Sauvegarde du trajet
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO path_history2 (lat, lon) VALUES (%s, %s)",
            (lat, lon)
        )
        db.commit()
    finally:
        if db.is_connected():
            db.close()

    return {
        "status": "ok",
        "position": {"lat": lat, "lon": lon},
        "sources": len(points)
    }

@app.get("/path")
async def get_path():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT lat, lon FROM path_history2 ORDER BY timestamp ASC")
    res = cursor.fetchall()
    db.close()
    return res

# ---------------- MAIN ----------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
