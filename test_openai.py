# import os
# from groq import Groq
# from dotenv import load_dotenv
#
# load_dotenv()
#
# api_key = os.getenv("GROQ_API_KEY")
#
# print("Groq API key loaded:", bool(api_key))
#
# client = Groq(api_key=api_key)
#
# response = client.chat.completions.create(
#     model="llama-3.1-8b-instant",
#     messages=[
#         {
#             "role": "user",
#             "content": "Hello! Reply with: Groq is working."
#         }
#     ]
# )
#
# print(response.choices[0].message.content)

import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

models = client.models.list()

for model in models.data:
    print(model.id)