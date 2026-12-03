
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from agent.prompts import get_system_prompt

from tools.productivity_tools import (
    create_task,
    list_tasks,
    complete_task,
    create_reminder,
    list_reminders,
    complete_reminder,
    delete_reminder,
    get_daily_planning_data,
    get_productivity_insights
)


# ----------------------------------
# ENVIRONMENT CONFIGURATION
# ----------------------------------

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

FALLBACK_MODEL = os.getenv(
    "GEMINI_FALLBACK_MODEL",
    "gemini-3.8-flash"
)

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file.")

client = genai.Client(api_key=API_KEY)


# ----------------------------------
# PYTHON TOOL REGISTRY
# ----------------------------------

TOOL_FUNCTIONS = {
    "create_task": create_task,
    "list_tasks": list_tasks,
    "complete_task": complete_task,
    "create_reminder": create_reminder,
    "list_reminders": list_reminders,
    "complete_reminder": complete_reminder,
    "delete_reminder": delete_reminder,
    "get_daily_planning_data": get_daily_planning_data,
    "get_productivity_insights": get_productivity_insights
}


# ----------------------------------
# GEMINI FUNCTION DECLARATIONS
# ----------------------------------

FUNCTION_DECLARATIONS = [

    types.FunctionDeclaration(
        name="create_task",
        description="Create a new personal task.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "due_date": {
                    "type": "string",
                    "description": "YYYY-MM-DD or empty string if unspecified"
                },
                "priority": {
                    "type": "string",
                    "enum": ["Low", "Medium", "High"]
                }
            },
            "required": ["title", "due_date", "priority"]
        }
    ),

    types.FunctionDeclaration(
        name="list_tasks",
        description="Retrieve the user's tasks.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["all", "pending", "completed"]
                }
            },
            "required": ["status"]
        }
    ),

    types.FunctionDeclaration(
        name="complete_task",
        description="Mark a task as completed using its ID.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "task_id": {"type": "integer"}
            },
            "required": ["task_id"]
        }
    ),

    types.FunctionDeclaration(
        name="create_reminder",
        description="Save a reminder in the MyChief database.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "reminder_date": {
                    "type": "string",
                    "description": "Date in YYYY-MM-DD format"
                }
            },
            "required": ["title", "reminder_date"]
        }
    ),

    types.FunctionDeclaration(
        name="list_reminders",
        description="Retrieve all saved reminders.",
        parameters_json_schema={
            "type": "object",
            "properties": {},
            "required": []
        }
    ),

    types.FunctionDeclaration(
        name="complete_reminder",
        description=(
            "Mark an existing reminder as completed "
            "using its reminder ID."
        ),
        parameters_json_schema={
            "type": "object",
            "properties": {
                "reminder_id": {"type": "integer"}
            },
            "required": ["reminder_id"]
        }
    ),

    types.FunctionDeclaration(
        name="delete_reminder",
        description=(
            "Permanently delete an existing reminder "
            "from the MyChief database using its reminder ID. "
            "First identify the correct reminder using list_reminders."
        ),
        parameters_json_schema={
            "type": "object",
            "properties": {
                "reminder_id": {"type": "integer"}
            },
            "required": ["reminder_id"]
        }
    ),

    types.FunctionDeclaration(
        name="get_daily_planning_data",
        description=(
            "Retrieve today's date, all pending tasks categorized by deadline, "
            "and upcoming reminders for creating a daily plan."
        ),
        parameters_json_schema={
            "type": "object",
            "properties": {},
            "required": []
        }
    ),

    types.FunctionDeclaration(
        name="get_productivity_insights",
        description=(
            "Retrieve productivity analytics including completed tasks, "
            "completion rates, priority breakdowns, pending tasks, "
            "overdue tasks, and daily completion trends. "
            "Use this tool when the user asks about weekly, monthly, "
            "or overall productivity."
        ),
        parameters_json_schema={
            "type": "object",
            "properties": {
                "period": {
                    "type": "string",
                    "enum": ["week", "month", "all"],
                    "description": (
                        "Choose week for this week, month for this month, "
                        "or all for all-time statistics."
                    )
                }
            },
            "required": ["period"]
        }
    )

]


GEMINI_TOOLS = [
    types.Tool(function_declarations=FUNCTION_DECLARATIONS)
]


# ----------------------------------
# GENERATION CONFIGURATION
# ----------------------------------

GENERATION_CONFIG = types.GenerateContentConfig(
    system_instruction=get_system_prompt(),
    tools=GEMINI_TOOLS,
    temperature=0.2
)


# ----------------------------------
# EXECUTE PYTHON TOOL
# ----------------------------------

def execute_tool(name, arguments):

    if name not in TOOL_FUNCTIONS:
        return {
            "success": False,
            "error": f"Unknown tool: {name}"
        }

    try:
        result = TOOL_FUNCTIONS[name](**arguments)
        return result

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


# ----------------------------------
# RETRY AND FALLBACK LOGIC
# ----------------------------------

RETRYABLE_ERRORS = {429, 500, 502, 503, 504}


def generate_with_fallback(history):

    models_to_try = [MODEL]

    if FALLBACK_MODEL != MODEL:
        models_to_try.append(FALLBACK_MODEL)

    last_error = None

    for model in models_to_try:

        for attempt in range(2):

            try:
                print(
                    f"Trying Gemini model: {model} "
                    f"(attempt {attempt + 1})"
                )

                response = client.models.generate_content(
                    model=model,
                    contents=history,
                    config=GENERATION_CONFIG
                )

                print(f"Successfully generated response using {model}")

                return response

            except errors.APIError as error:

                last_error = error

                if error.code not in RETRYABLE_ERRORS:
                    raise

                print(
                    f"{model} returned error {error.code}."
                )

                if attempt == 0:
                    time.sleep(2)
                else:
                    print(f"Moving on from {model}.")

            except Exception:
                raise

    raise last_error


# ----------------------------------
# MAIN AGENT ORCHESTRATOR
# ----------------------------------

def run_agent(user_message, conversation_history=None):

    if conversation_history is None:
        conversation_history = []

    history = list(conversation_history)

    history.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=user_message)
            ]
        )
    )

    activity_log = []

    # Maximum six tool-calling rounds
    for step in range(6):

        response = generate_with_fallback(history)

        if not response.candidates:
            return {
                "answer": "Gemini did not return a response. Please try again.",
                "history": history,
                "activity": activity_log
            }

        model_content = response.candidates[0].content

        if model_content is not None:
            history.append(model_content)

        function_calls = response.function_calls or []

        # No function call means the model has finished.
        if not function_calls:

            return {
                "answer": response.text or "No response generated.",
                "history": history,
                "activity": activity_log
            }

        function_response_parts = []

        # Execute requested Python functions
        for function_call in function_calls:

            name = function_call.name
            arguments = dict(function_call.args or {})

            print(f"Executing tool: {name}")
            print(f"Arguments: {arguments}")

            result = execute_tool(name, arguments)

            print(f"Tool result: {result}")

            activity_log.append({
                "tool": name,
                "arguments": arguments,
                "result": result
            })

            function_response_parts.append(
                types.Part.from_function_response(
                    name=name,
                    response={
                        "result": result
                    }
                )
            )

        # Send tool results back to Gemini
        history.append(
            types.Content(
                role="user",
                parts=function_response_parts
            )
        )

    return {
        "answer": (
            "I reached the maximum tool execution limit. "
            "Please try breaking your request into smaller steps."
        ),
        "history": history,
        "activity": activity_log
    }
