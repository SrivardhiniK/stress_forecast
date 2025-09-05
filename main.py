import pickle
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, conint
from datetime import datetime
import database  # Your database.py file
import auth      # Your auth.py for authentication


# Load model on startup
with open('model/stress_model.pkl', 'rb') as f:
    model = pickle.load(f)

app = FastAPI()
database.init_db()


# Pydantic models
class StressFeatures(BaseModel):
    heart_rate: float
    activity_level: float
    sleep_hours: float
    mood_score: float


from pydantic import BaseModel, validator
from datetime import datetime

class MoodEntry(BaseModel):
    user_id: int
    mood_score: int
    timestamp: datetime

    @validator('user_id')
    def user_id_positive(cls, v):
        if v <= 0:
            raise ValueError('user_id must be > 0')
        return v

    @validator('mood_score')
    def mood_score_range(cls, v):
        if not (0 <= v <= 10):
            raise ValueError('mood_score must be between 0 and 10')
        return v



class WearableDataEntry(BaseModel):
    timestamp: datetime
    heart_rate: float
    activity_level: float
    sleep_hours: float


# Authentication endpoints
app.post("/register")(auth.register)
app.post("/token")(auth.login)


# Protected Mood Logging endpoint
@app.post("/add-mood")
def add_mood(entry: MoodEntry, user=Depends(auth.get_current_user), conn=Depends(database.get_db)):
    try:
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO mood_data (timestamp, user_id, mood_score) VALUES (?, ?, ?)',
            (entry.timestamp.isoformat(), user["user_id"], entry.mood_score))
        conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    return {"status": f"Mood logged for user {user['username']}"}


# Wearable Data Logging endpoint (add auth if needed)
@app.post("/add-wearable-data")
def add_wearable_data(entry: WearableDataEntry, conn=Depends(database.get_db)):
    try:
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO wearable_data (timestamp, heart_rate, activity_level, sleep_hours) VALUES (?, ?, ?, ?)',
            (entry.timestamp.isoformat(), entry.heart_rate, entry.activity_level, entry.sleep_hours))
        conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    return {"status": "Wearable data logged successfully to DB"}


# Prediction endpoint using user ID to fetch latest data, protected with auth
@app.get("/predict-stress/{user_id}")
def predict_stress(user_id: int, user=Depends(auth.get_current_user), conn=Depends(database.get_db)):
    cursor = conn.cursor()

    cursor.execute(
        'SELECT heart_rate, activity_level, sleep_hours FROM wearable_data ORDER BY timestamp DESC LIMIT 1')
    wearable = cursor.fetchone()

    cursor.execute(
        'SELECT mood_score FROM mood_data WHERE user_id = ? ORDER BY timestamp DESC LIMIT 1',
        (user_id,))
    mood = cursor.fetchone()

    if not wearable or not mood:
        raise HTTPException(status_code=400, detail="Insufficient data to predict stress")

    X = [[wearable[0], wearable[1], wearable[2], mood[0]]]
    pred = model.predict(X)[0]
    levels = {0: "Low", 1: "Moderate", 2: "High"}

    return {"prediction": levels[pred]}
@app.get("/recommendations")
def get_recommendations():
    # For now, a fixed example recommendation
    return {"recommendation": "Try deep breathing exercises for 5 minutes."}
def generate_recommendation(level: str) -> str:
    if level == "High":
        return "Try deep breathing exercises for 5 minutes."
    elif level == "Moderate":
        return "Consider a short walk or meditation."
    else:
        return "Great job keeping stress low! Keep it up."
from fastapi import Depends, HTTPException

@app.get("/recommendations")
def recommendations(user=Depends(auth.get_current_user), conn=Depends(database.get_db)):
    cursor = conn.cursor()

    cursor.execute('''
        SELECT heart_rate, activity_level, sleep_hours FROM wearable_data
        ORDER BY timestamp DESC LIMIT 1
    ''')
    wearable = cursor.fetchone()

    cursor.execute('''
        SELECT mood_score FROM mood_data
        WHERE user_id = ?
        ORDER BY timestamp DESC LIMIT 1
    ''', (user["user_id"],))
    mood = cursor.fetchone()

    if not wearable or not mood:
        raise HTTPException(status_code=400, detail="Insufficient data to generate recommendation.")

    X = [[wearable[0], wearable[1], wearable[2], mood[0]]]
    pred = model.predict(X)[0]
    levels = {0: "Low", 1: "Moderate", 2: "High"}
    stress_level = levels[pred]

    recommendation = generate_recommendation(stress_level)

    return {"stress_level": stress_level, "recommendation": recommendation}
