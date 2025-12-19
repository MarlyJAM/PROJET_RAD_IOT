from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
import mysql.connector

app = FastAPI()

# Autorisation pour que la carte puisse interroger le serveur
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

db_config = {"host": "localhost", "user": "root", "password": "", "database": "wifi_db"}

@app.post("/geolocate")
async def geolocate(data: dict = Body(...)):
    db = None
    try:
        aps = data.get("aps", [])
        db = mysql.connector.connect(**db_config)
        # AJOUT DE BUFFERED=TRUE ICI
        cursor = db.cursor(dictionary=True, buffered=True)
        
        tw = 0; w_lat = 0; w_lon = 0; count = 0
        
        for ap in aps:
            mac_address = ap.get('mac', '').lower()
            rssi_value = ap.get('rssi', -100)
            
            cursor.execute("SELECT latitude, longitude FROM wifi_discovery WHERE mac = %s", (mac_address,))
            res = cursor.fetchone()
            
            if res:
                weight = 1 / pow(abs(rssi_value), 4)
                w_lat += float(res['latitude']) * weight
                w_lon += float(res['longitude']) * weight
                tw += weight
                count += 1

        if count >= 1:
            f_lat = w_lat / tw
            f_lon = w_lon / tw
            cursor.execute("INSERT INTO path_history (lat, lon) VALUES (%s, %s)", (f_lat, f_lon))
            db.commit()
            return {"lat": f_lat, "lon": f_lon, "points": count}
        
        return {"error": "Points inconnus"}

    except Exception as e:
        print(f"ERREUR : {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db and db.is_connected():
            db.close()

@app.get("/path")
async def get_path():
    db = mysql.connector.connect(**db_config)
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT lat, lon FROM path_history ORDER BY timestamp ASC")
    res = cursor.fetchall()
    db.close()
    return res

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)