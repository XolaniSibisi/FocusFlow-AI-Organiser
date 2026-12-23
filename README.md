# FocusFlow: AI-powered personal organiser

FocusFlow turns messy meeting notes and transcripts into summaries and trackable tasks. It is designed for a developer juggling work, study, and side projects.

## Features
- Paste notes and receive a short summary and extracted action items.
- Track tasks across multiple notes in SQLite, with owner, due date, priority and status.
- Daily focus view highlights overdue and high-priority tasks.
- Search and filter tasks; mark them To do, In progress or Done.
- Expand saved notes to see summaries and original text.
- Gemini-powered structured extraction when an API key is provided; rule-based offline fallback when not.


### Gemini API Configuration

FocusFlow uses environment variables stored in a `.env` file to securely manage the Gemini API key.

**1. Install the required dependency**

```text
pip install python-dotenv
```

**2. Create a `.env` file**

In the project's root directory, create a `.env` file alongside `app.py`.

Add the following configuration:

```text
GEMINI_API_KEY=your_actual_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Replace `your_actual_api_key` with your Gemini API key obtained from Google AI Studio.

**3. Load the environment variables**

The application uses `python-dotenv` to load the configuration automatically:

- `load_dotenv()` loads the environment variables from `.env`.
- `os.getenv('GEMINI_API_KEY', '').strip()` securely retrieves the API key.

**4. Run the application**

Requires **Python 3.10+**.

1. Download or clone the repository.
2. In a terminal, change into the `focusflow` folder.
3. Run `python app.py` (on some systems, `python3 app.py`).
4. Open http://localhost:8000 in a browser.

The app creates `focusflow.db` automatically.

**Security notes**
API keys are server-side environment variables. `.gitignore` excludes databases and secrets. This is a local demo, not a hardened public service; notes sent to Gemini are transmitted to Google's API when enabled.

**Note:** If Gemini is unavailable, FocusFlow automatically switches to its offline extraction mode.

Get a key from Google AI Studio. The default model is `gemini-3.5-flash-lite`; change it with `GEMINI_MODEL` if your account requires another model. Without a key, the app still works in offline mode, but extraction is more limited. Do not commit keys or `.env` files.

## Decisions and why
- **Python standard library HTTP server:** zero third-party dependencies, quick to run and easy to inspect. Local demo only, not a production deployment.
- **SQLite:** persistent storage without database setup.
- **Gemini JSON output:** asks for explicit tasks, owners and ISO dates; validates the result before storing it.
- **No invented owners or deadlines:** unknown values stay blank.
- **Offline fallback:** ensures the demo still runs without an API key or network, though it only detects explicit action-like lines and ISO dates.
- **Daily focus:** highlights overdue work first, then task priority and deadline.

## Three sample note sets
Use `samples/01_sprint_planning.txt`, `samples/02_study_group.txt`, and `samples/03_side_project.txt`. Paste each into the UI as a separate note. They cover workplace planning, studies, and a side project.

## Testing
Run `python -m unittest discover -s tests -v` from the project folder. The tests verify extraction, task validation, persistence and status updates. Manually paste each sample into the UI and check the resulting summaries and tasks. AI output can vary by model, so always review it.

## How I Used AI to Build It

I used AI as a development support tool to accelerate implementation, explore alternative approaches, and assist with troubleshooting. Rather than relying entirely on AI-generated solutions, I focused on understanding the implementation, evaluating suggestions, and refining the application based on testing results.

I made deliberate decisions around the application's architecture, data storage, and AI integration to keep the solution simple, maintainable, and practical.

During development, I identified and addressed issues with task extraction, including incorrectly identified owners and missing deadlines. I also investigated a Gemini API integration issue and resolved it by examining the API error response and updating the model configuration.

**Responsible AI Usage and Security**

I recognise the importance of protecting organisational data when working with AI tools. For this project, I followed these principles:

- **API key security:** Stored credentials in environment variables using a `.env` file and excluded sensitive configuration files from version control.
- **Human oversight:** Reviewed and tested AI-generated suggestions rather than assuming they were always correct.
- **Data accuracy:** Improved task extraction and validation to reduce incorrect or misleading outputs.
- **Controlled AI integration:** Implemented a fallback mechanism so the application remains functional when the AI service is unavailable.

This approach allowed me to benefit from AI-assisted development while maintaining responsibility for the application's functionality, security, and reliability.

## An AI mistake and what I did about it

During development, FocusFlow initially failed to connect to Gemini because the configured gemini-2.5-flash model was no longer available to new users. I investigated the HTTP 404 response, identified the recommended replacement model gemini-3.5-flash-lite, and updated the configuration. I also improved the offline extraction logic after testing revealed that it failed to identify task owners and deadlines from natural-language notes.

## With more time
- Add task editing, deletion and duplicate detection.
- Add authentication and project grouping.
- Add reminders and calendar integration.
- Add extraction confidence and explicit source-line citations.
- Deploy behind a production WSGI/ASGI server with HTTPS and rate limits.
