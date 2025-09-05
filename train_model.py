import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import pickle

# Load the data
df = pd.read_csv('data/wearable_data.csv')
mood = pd.read_csv('data/mood_data.csv')

# For demo, say: high heart rate + low mood = high stress
df = df.merge(mood[['timestamp', 'mood_score']], on='timestamp')
df['stress_level'] = df.apply(lambda row: 2 if (row['heart_rate'] > 100 and row['mood_score'] < 5)
                              else (1 if row['heart_rate'] > 90 else 0), axis=1)

X = df[['heart_rate', 'activity_level', 'sleep_hours', 'mood_score']]
y = df['stress_level']

model = RandomForestClassifier()
model.fit(X, y)

# Save the model
import os
os.makedirs('model', exist_ok=True)
with open('model/stress_model.pkl', 'wb') as f:
    pickle.dump(model, f)

print("Model trained and saved!")



