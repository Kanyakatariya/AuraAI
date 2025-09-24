# data/models/predict.py

import os
import json
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def predict_mental_state(user_input):
    """
    Predicts mental state using GPT and also provides tailored suggestions + resources.
    """
    summary = "\n".join([f"{k}: {v}" for k, v in user_input.items()])

    prompt = f"""
    You are a mental wellness assistant.
    Based on the following user data, determine their mental state and provide:
    1. A short state label (e.g., Mentally Well, Moderate, Stressed, Unwell, Critical, or another relevant state)
    2. A personalized tip (1–2 sentences)
    3. 2 helpful resources (video/blog/article) with title and URL

    User data:
    {summary}

    Return your answer in this JSON format:
    {{
        "label": "string",
        "tip": "string",
        "resources": [
            {{"type": "video/blog/article", "title": "string", "url": "string"}},
            {{"type": "video/blog/article", "title": "string", "url": "string"}}
        ]
    }}
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You provide supportive mental health feedback."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        gpt_output = response.choices[0].message.content.strip()
        data = json.loads(gpt_output)
        return data.get("label", "Unknown"), data.get("tip", ""), data.get("resources", []), user_input
    except Exception as e:
        print(f"Error during prediction: {e}")
        return "Error", f"Prediction failed: {str(e)}", [], user_input

def analyze_weekly_entries(weekly_entries):
    """
    Analyzes a week's worth of journal entries for emotional patterns.
    """
    full_text = ""
    for entry in weekly_entries:
        full_text += f"**{entry['date']}**: {entry['text']}\n"

    prompt = f"""
    You are an AI wellness coach. Review the following week's journal entries and provide a comprehensive summary. Your analysis should include:
    1. A narrative of the weekly mood arc (e.g., "Your mood was neutral at the start of the week but became more positive towards the weekend.").
    2. The main emotional themes or recurring keywords.
    3. A concluding positive insight or gentle suggestion for the upcoming week.

    Weekly Journal Entries:
    {full_text}

    Return your analysis in this JSON format:
    {{
        "mood_arc": "string",
        "main_themes": ["string", "string"],
        "insight": "string"
    }}
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an empathetic AI wellness coach. Your analysis is insightful and supportive."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.6
        )
        gpt_output = response.choices[0].message.content.strip()
        data = json.loads(gpt_output)
        return data
    except Exception as e:
        # This is the key change: it will print the specific error
        print(f"Error during weekly analysis: {e}")
        return {
            "mood_arc": "Could not generate weekly summary due to an error.",
            "main_themes": [],
            "insight": "Please try again later."
        }