from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def get_dynamic_suggestion(user_input):
    prompt = f"""
    You are a mental health assistant. Based on the following user state:
    {user_input}
    Provide:
    1. A short label for their mental state
    2. A helpful suggestion/tip
    3. 2 helpful resources in JSON format (each with type, title, url)
    Respond in pure JSON format.
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful AI that returns structured mental health suggestions."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )

        # FIX: Access content correctly
        gpt_output = response.choices[0].message.content
        return gpt_output

    except Exception as e:
        return str(e)
