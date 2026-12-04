import os
from typing import Dict, List  
from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.prompts import get_system_prompt
from src.tools import ALL_TOOLS, get_expenses, log_expense, delete_expense, set_category_budget

load_dotenv()  # Load environment variables from .env file

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_ID = "gemini-3.5-flash-lite"
TOOL_MAPS = {
    "log_expense": log_expense,
    "get_expenses": get_expenses,
    "delete_expense": delete_expense,
    "set_category_budget": set_category_budget,
}
import os
from typing import Dict, List
from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.prompts import get_system_prompt
from src.tools import ALL_TOOLS, delete_expense, get_expenses, log_expense, set_category_budget

load_dotenv()

# Initialize Gemini client (reads GEMINI_API_KEY from .env)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_ID = "gemini-3.5-flash-lite"

# Map function names to actual Python callables
TOOL_MAP = {
    "log_expense": log_expense,
    "get_expenses": get_expenses,
    "delete_expense": delete_expense,
    "set_category_budget": set_category_budget,
}


def chat_with_llm(user_message: str, chat_history: List[Dict[str, str]]) -> str:
    contents = [
        types.Content(
            role="model" if h["role"] == "assistant" else h["role"],
            parts=[types.Part.from_text(text=h["content"][0]["text"] if isinstance(h["content"], list) else h["content"])],
        )
        for h in chat_history
    ]
    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_message)],
        )
    )
    config = types.GenerateContentConfig(
        system_instruction=get_system_prompt(),
        tools=ALL_TOOLS,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.2,
    )
    while True:
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=contents,
            config=config,
        )
        if response.function_calls:
            tool_response_parts = []
            for fn_call in response.function_calls:
                print("Tool requested:", fn_call.name)
                print("Arguments:", dict(fn_call.args))

                fn_name = fn_call.name
                fn_args = dict(fn_call.args) if fn_call.args else {}
                if fn_name in TOOL_MAP:
                    result = TOOL_MAP[fn_name](**fn_args)
                else:
                    result = {"status": "error", "message": f"Unknown tool: {fn_name}"}

                tool_response_parts.append(
                    types.Part.from_function_response(
                        name=fn_name,
                        response={"result": result},
                    )
                )
            contents.append(types.Content(role="user", parts=tool_response_parts))
                
        else:
            return response.text or "Done."
    