# MyChief AI — Your Personal AI Chief of Staff

An AI-powered productivity assistant that helps users manage tasks, organize reminders, plan their day, and understand their productivity through natural-language conversations.

## Overview

MyChief AI is an intelligent personal productivity assistant built using Python, Streamlit, SQLite, and Google's Gemini API.

Instead of manually navigating multiple productivity tools, users can interact with MyChief through a conversational AI interface.

MyChief understands user requests, selects appropriate productivity tools, executes actions, and retrieves information from its database.

The goal is to make everyday productivity management simpler, smarter, and more accessible.

## Key Features

### 1. AI-Powered Assistant
- Natural-language interaction using Google Gemini.
- Intelligent tool selection and execution.
- Conversational task and reminder management.
- Context-aware productivity assistance.

### 2. Task Management
- Create tasks with titles, deadlines, and priorities.
- View all, pending, and completed tasks.
- Complete tasks through the dashboard or AI assistant.
- Organize tasks by deadlines and priority.

### 3. Smart Reminder Management
- Create reminders.
- View saved reminders.
- Mark reminders as completed.
- Delete reminders through the application or AI assistant.

### 4. Daily Planning Intelligence
- Retrieve pending tasks and upcoming reminders.
- Identify overdue and approaching deadlines.
- Recommend task execution order.
- Generate suggested daily schedules.

### 5. Productivity Analytics
- View task completion statistics.
- Track completion rates.
- Analyze priority distribution.
- Explore productivity trends across different periods.

### 6. Upcoming Deadlines
- Identify overdue tasks.
- Highlight tasks due today.
- Display approaching deadlines.

### 7. Persistent Database
- SQLite-based data storage.
- Tasks and reminders remain saved after application restarts.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| AI Model | Google Gemini API |
| AI Integration | Google Gen AI SDK |
| Database | SQLite |
| Data Analysis | Pandas |
| Environment Management | Python dotenv |

## System Architecture

MyChief AI follows a modular architecture.

```text
                 USER
                   |
                   v
          STREAMLIT INTERFACE
                   |
                   v
             AI ASSISTANT
                   |
                   v
          GEMINI AI ORCHESTRATOR
                   |
          TOOL SELECTION
                   |
       +-----------+-----------+
       |           |           |
       v           v           v
   Task Tools  Reminder Tools  Analytics
       |           |           |
       +-----------+-----------+
                   |
                   v
             SQLITE DATABASE
                   |
                   v
            TOOL RESPONSE
                   |
                   v
             GEMINI AI
                   |
                   v
             USER RESPONSE
```

## Project Structure

```text
MyChief-AI/
│
├── app.py
├── requirements.txt
├── .env
├── .gitignore
│
├── agent/
│   ├── __init__.py
│   ├── prompts.py
│   └── orchestrator.py
│
├── tools/
│   └── productivity_tools.py
│
└── database/
    └── db.py
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- pip package manager
- Visual Studio Code (recommended)
- Google Gemini API key

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Navigate into the project:

```bash
cd MyChief-AI
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

Ensure `requirements.txt` contains:

```text
streamlit
google-genai
python-dotenv
pandas
```

### Step 4: Configure Gemini API

Obtain an API key from Google AI Studio:

https://aistudio.google.com/

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_actual_api_key

GEMINI_MODEL=gemini-3.5-flash-lite

GEMINI_FALLBACK_MODEL=gemini-3.8-flash
```

Use model identifiers currently available to your API account. The values above reflect the project's configured models and should be changed if model availability changes.

**Important:** Never upload your actual API key to GitHub.

### Step 5: Run the Application

```bash
streamlit run app.py
```

The application will open in your browser, usually at:

```text
http://localhost:8501
```

## How to Use MyChief AI

1. Open the Dashboard to view productivity statistics and upcoming deadlines.
2. Navigate to AI Assistant to interact with MyChief.
3. Ask it to create, retrieve, complete, or delete tasks and reminders.
4. Request a daily plan to organize pending work.
5. Explore productivity analytics to understand task completion patterns.

### Example Commands

```text
Create a high-priority task titled "Prepare project report"
with a due date of 2026-12-04.
```

```text
Show me all my pending tasks.
```

```text
Plan my day based on my pending tasks and reminders.
```

```text
Remind me to review my hackathon presentation tomorrow.
```

```text
Mark task ID 11 as completed.
```

```text
Show my weekly productivity insights.
```

## Error Handling and Reliability

MyChief AI includes:

- Input validation for task and reminder operations.
- Handling of nonexistent task and reminder IDs.
- Gemini API retry logic for selected temporary errors.
- Configurable fallback model support.
- Persistent SQLite storage.

The API failure handling was also tested using a simulated HTTP 503 error.

## Testing

The application has undergone functional testing covering:

- Application startup.
- Task creation and completion.
- Reminder creation, completion, and deletion.
- AI tool execution.
- Daily planning.
- Productivity analytics.
- Deadline identification.
- Database persistence after restarting the application.
- Invalid task and reminder IDs.
- Empty task title validation.
- Simulated Gemini API failure.
- End-to-end AI task management workflow.

## Future Enhancements

Potential future improvements include:

- Calendar integration.
- Email and notification integration.
- More personalized scheduling.
- Advanced productivity recommendations.
- Voice-based interaction.
- Multi-user authentication and cloud deployment.

## Security Notes

- Keep API credentials in environment variables.
- Do not commit `.env` to version control.
- Do not expose private database files or API credentials in public repositories.
- Validate user inputs before database operations.

## Contributor

Divija Sri Naidu M Developed as Homingo  hackathon project.

**Project:** MyChief AI
**Category:** AI Agents 
**Technologies:** Python, Streamlit, Gemini API, SQLite

---

*MyChief AI — Your Personal AI Chief of Staff.*
