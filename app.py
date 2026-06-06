import streamlit as st 
import google.generativeai as genai
import pandas as pd
import os # Operating system library to access environment variables
from datetime import datetime
from dotenv import load_dotenv
import mysql.connector


#Load the API KEY from the .env file
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
#We need to define what model we want to use. 
model = genai.GenerativeModel("gemini-2.5-flash")

#Page SetUp 
st.set_page_config(page_title="AI Daily Planner ",layout="wide")
st.title("Personal AI Daily Planner & Reflection Journal")
st.caption("Your AI daily companion")

#Save entry to MySQL database
def save_entry(entry_type, content, mood=None):
    """Insert a new entry into the MySQL database."""
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO journal_entries (date, type, content, mood) VALUES (%s, %s, %s, %s)",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), entry_type, content, mood)
    )
    conn.commit()
    cursor.close()
    conn.close()

#Function to send a prompt to the model and get a response
def ask_gemini(prompt):
   try:
       response = model.generate_content(prompt)
       return response.text
   except Exception as e:
       return f"Error : {e}"

#Tabs 
tab1,tab2,tab3,tab4 = st.tabs(["☀️ Morning","☁️ Mood","🌙 Evening","📈 Insights"])

# --- MORNING PLANNER ---
with tab1:
    st.subheader("Plan your day")
    task = st.text_area("What do you want to get done today?",
                        placeholder="e.g. Finish math homework , read 20 pages,gym at 6Pm")
    if st.button("Get my plan",key="plan"):
        if task.strip():
            with st.spinner("Generating your plan..."):
                 prompt = f"""You are a friendly productivity coach. The user listed these tasks for today:

{task}

Give a short response (under 150 words) with:
1. A suggested priority order
2. Rough time blocks
3. One warning if the day looks overpacked, OR one encouragement if it looks balanced.

Be warm, practical, and concise."""
                 plan = ask_gemini(prompt)
                 st.success(plan)
                 save_entry("morning",task)
        else:
            st.warning("Please enter some tasks to get a plan!")

with tab2:
    st.subheader("How are you feeling?")
    mood = st.slider("Mood Level",1,10,5,
                     help = "1 = really low, 10 = amazing")
    feeling_note = st.text_area("Anything on your mind? (optional)")

    if st.button("Check in", key = "mood"):
        with st.spinner("Reflecting..."):
            prompt = f"""he user rated their mood {mood}/10. They added: "{feeling_note or 'nothing'}".

Respond in under 100 words. Be warm and human. If mood is low (1-4), offer one gentle coping idea. If mid (5-7), offer encouragement. If high (8-10), celebrate with them.
"""        
            response = ask_gemini(prompt)
            st.info(response)
            save_entry("mood",feeling_note,mood)

with tab3:
    st.subheader("Reflect on today")
    reflection = st.text_area("How did today go ? ",
                              placeholder = "What went wel? What was hard?")
    if st.button("Reflect",key = "reflect"):
        if reflection.strip():
            with st.spinner("Reflecting..."):
                prompt = f"""The user is journaling about their day:

{reflection}

In under 150 words:
1. Highlight one win you noticed
2. Gently name one struggle (if any)
3. Suggest one small thing to try tomorrow

Be kind, specific, and avoid clichés."""
                response = ask_gemini(prompt)
                st.success(response)
                save_entry("evening",reflection)
        else:
            st.warning("Please write something to reflect on!")

with tab4:
    st.subheader("Your Patterns")
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )
        df = pd.read_sql("SELECT * FROM journal_entries", conn)#Read all entries from the database
        conn.close()

        mood_df = df[df["type"] == "mood"].copy()#Take only mood entries to analyze

        if not mood_df.empty:#If there are mood entries, show the chart
            mood_df["date"] = pd.to_datetime(mood_df["date"])
            st.line_chart(mood_df.set_index("date")["mood"])
            st.metric("Average mood", f"{mood_df['mood'].mean():.1f}/10")
            st.metric("Entries logged", len(df))
        else:
            st.info("Log a few mood check-ins to see your trends here!")
    except Exception as e:
        st.info("No journal entries yet. Start with the Morning tab!")
