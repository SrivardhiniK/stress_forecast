import streamlit as st
import sqlite3
import pandas as pd
import pickle
from datetime import datetime
from auth import hash_password, verify_password
from database import DATABASE


# Load ML model
with open('model/stress_model.pkl', 'rb') as f:
    model = pickle.load(f)


# Helper DB functions
def get_user(username):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("SELECT id, username, hashed_password FROM users WHERE username=?", (username,))
    row = cur.fetchone()
    conn.close()
    return row


def register_user(username, password):
    if get_user(username):
        return False, "Username already exists."
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("INSERT INTO users (username, hashed_password) VALUES (?, ?)", (username, hash_password(password)))
    conn.commit()
    conn.close()
    return True, "Registration successful!"


def add_mood(user_id, mood_score):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("INSERT INTO mood_data (timestamp, user_id, mood_score) VALUES (?, ?, ?)", (ts, user_id, mood_score))
    conn.commit()
    conn.close()


def add_wearable(user_id, heart_rate, activity_level, sleep_hours):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO wearable_data (timestamp, user_id, heart_rate, activity_level, sleep_hours) VALUES (?, ?, ?, ?, ?)",
        (ts, user_id, heart_rate, activity_level, sleep_hours)
    )
    conn.commit()
    conn.close()


def get_history(user_id):
    conn = sqlite3.connect(DATABASE)
    mood = pd.read_sql(f"SELECT timestamp, mood_score FROM mood_data WHERE user_id={user_id} ORDER BY timestamp DESC", conn)
    wearable = pd.read_sql(f"SELECT timestamp, heart_rate, activity_level, sleep_hours FROM wearable_data WHERE user_id={user_id} ORDER BY timestamp DESC", conn)
    conn.close()
    return mood, wearable


def predict_stress(mood_score, heart_rate, activity_level, sleep_hours):
    x = [[heart_rate, activity_level, sleep_hours, mood_score]]
    pred = model.predict(x)[0]
    mapping = {0: "Low", 1: "Medium", 2: "High"}
    return mapping.get(pred, "Unknown")


# Initialize session state variables
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = None
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "show_dashboard" not in st.session_state:
    st.session_state.show_dashboard = False


st.title("Stress Forecast Dashboard (Streamlit Version)")


# Show login/register pages if not logged in or dashboard not requested yet
if not st.session_state.logged_in or not st.session_state.show_dashboard:
    tab1, tab2 = st.tabs(["Login", "Register"])


    with tab1:
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login"):
            user = get_user(username)
            if user and verify_password(password, user[2]):
                st.session_state.user_id = user[0]
                st.session_state.username = user[1]
                st.success("Login successful!")
                st.session_state.logged_in = True
            else:
                st.error("Invalid username or password.")
        if st.session_state.logged_in:
            if st.button("Continue to Dashboard"):
                st.session_state.show_dashboard = True


    with tab2:
        nuser = st.text_input("New Username", key="reg_username")
        npassword = st.text_input("New Password", type="password", key="reg_password")
        if st.button("Register"):
            ok, msg = register_user(nuser, npassword)
            if ok:
                st.success(msg)
            else:
                st.error(msg)


# Show dashboard if logged in and chose to continue
else:
    st.markdown(f"Hello, **{st.session_state.username}**!")
    if st.button("Logout"):
        st.session_state.user_id = None
        st.session_state.username = None
        st.session_state.logged_in = False
        st.session_state.show_dashboard = False


    st.header("Log Your Mood")
    mood = st.slider("Mood Score (0-10)", 0, 10, 5)
    if st.button("Submit Mood"):
        add_mood(st.session_state.user_id, mood)
        st.success("Mood logged!")


    st.header("Add Wearable Data")
    col1, col2, col3 = st.columns(3)
    with col1:
        hr = st.number_input("Heart Rate", min_value=30, max_value=200, value=75)
    with col2:
        act = st.number_input("Activity", min_value=0.0, value=0.0)
    with col3:
        sleep = st.number_input("Sleep (hrs)", min_value=0.0, value=7.0)
    if st.button("Submit Wearable Data"):
        add_wearable(st.session_state.user_id, hr, act, sleep)
        st.success("Wearable data logged!")


    st.header("Your Data")
    m, w = get_history(st.session_state.user_id)
    st.subheader("Mood History")
    st.dataframe(m)
    st.subheader("Wearable Data History")
    st.dataframe(w)


    st.header("Stress Prediction")
    if not m.empty and not w.empty:
        latest_mood = m.iloc[0]['mood_score']
        latest_wear = w.iloc[0]
        prediction = predict_stress(
            latest_mood,
            latest_wear['heart_rate'],
            latest_wear['activity_level'],
            latest_wear['sleep_hours']
        )
        st.info(f"Predicted Stress Level: **{prediction}**")
    else:
        st.warning("Please log some mood and wearable data to get a prediction.")


st.caption("Made with ❤️ for your project.")
