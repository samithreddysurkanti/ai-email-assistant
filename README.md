# AI Email Assistant

A Flask app that helps a marketing team handle replies from content creators. Paste an email, and an
OpenAI model classifies it, extracts the key facts and drafts a reply. A human reviews every draft.
**The app never sends email.**

![Dashboard listing processed emails and their statuses](docs/images/dashboard.png)

## Project status

The full workflow runs in demo mode, which uses keyword rules instead of AI. The OpenAI integration is
written and tested against a fake client, but **it has not been run with a live API key yet**.

## Features

- Sorts emails into five categories: interested, not interested, pricing inquiry, collaboration
  request and general inquiry
- Extracts the sender, intent and important details as structured JSON
- Validates every field of the AI's answer and retries unreadable JSON once
- Flags risky results for review, with a plain-English reason for each flag
- Blocks approval while a reply still has blanks such as `[ADD BUDGET]`
- Stores emails, AI suggestions and human edits in SQLite
- Measures accuracy, invalid JSON rate and human review rate on a labeled dataset

![An email flagged for review because the reply has a blank to fill in](docs/images/review.png)

**Built with:** Python, Flask, OpenAI API, SQLite, HTML, CSS, JavaScript and pytest

## Run it (Windows PowerShell)

Requires Python 3.10 or newer (developed on 3.13).

```powershell
git clone https://github.com/samithreddysurkanti/ai-email-assistant.git
cd ai-email-assistant
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env     # skip if .env already exists
python run.py                   # open http://127.0.0.1:5000
```

Add your key to `.env` as `OPENAI_API_KEY=...`. To explore the interface without a key, set
`AI_MODE=demo`. Demo mode uses keyword rules, not AI, and the app says so on every page.
Restart the app after changing `.env`.

| Task | Command |
| --- | --- |
| Run the tests (free, no key needed) | `python -m pytest` |
| Measure quality (about 25 paid requests) | `python -m evaluation.evaluate` |

## How it works

```mermaid
flowchart TD
    A[Browser] -->|pasted email| B[routes.py]
    B --> C[service.py: runs the workflow]
    C -->|save the email| G[(SQLite via database.py)]
    C -->|analyze| D[ai_client.py: OpenAI or demo rules]
    D -->|JSON text| E[validation.py: is the answer usable?]
    E --> F[review.py: should a human look closer?]
    F -->|save the result| G
    G --> H[Human edits, approves or rejects]
```

| File | Purpose |
| --- | --- |
| `run.py` | Starts the app |
| `email_assistant/config.py` | Reads settings from `.env` |
| `email_assistant/schema.py` | The categories and JSON fields the AI must return |
| `email_assistant/ai_client.py` | The prompt, the OpenAI request and friendly error messages |
| `email_assistant/validation.py` | Checks the AI's JSON, field by field |
| `email_assistant/review.py` | Rules that flag a result for review |
| `email_assistant/service.py` | The workflow: analyze, save, approve, reject, retry |
| `email_assistant/database.py` | All SQLite code |
| `email_assistant/routes.py` | Web pages and form handling |
| `evaluation/` | Labeled emails and the script that measures quality |
| `tests/` | Automated tests, using a fake AI |

## Design decisions

**No fake confidence score.** The model reports high, medium or low certainty, shown as its own
opinion. Code adds checks it can verify. An email is flagged for review when:

- the model reports medium or low certainty
- a field is missing or invalid
- the sender's name, address or the supporting quote is not in the original email
- the reply contains a number that is not in the email, such as an invented price
- the reply has a blank to fill in, such as `[ADD BUDGET]`
- the email is very short, or seems to contain instructions aimed at the AI

"Draft ready" means no check was triggered. It does not mean the draft is correct.

**Validation even with structured outputs.** OpenAI's strict mode should return matching JSON, but
answers can be cut off, and correctly shaped data can still be wrong. Unreadable JSON is retried once.

**Nothing is lost.** Emails are saved before the AI is called. The AI's version and the human's edited
version are stored separately.

## Quality metrics

- **Classification accuracy:** correct categories / all emails. No usable answer counts as wrong.
- **Invalid JSON rate:** unreadable responses / all AI responses, including retries.
- **Human review rate:** flagged emails / all emails.

The dataset has 25 short, fictional emails, 5 per category. Results show up on the Quality page.

| Classifier | Accuracy | Invalid JSON | Human review |
| --- | --- | --- | --- |
| Demo keyword rules (baseline, not AI) | 48% (12/25) | 0% (0/25) | 88% (22/25) |
| OpenAI model | Not measured yet | Not measured yet | Not measured yet |

## Limitations

- 25 synthetic emails is too few to predict performance on real ones.
- The review rules miss some mistakes, such as a wrong category reported with high certainty.
- Emails that fail AI processing can be retried, but not yet answered by hand in the app.
- There is no login. Run it only on your own computer.
- Pasted emails are sent to OpenAI and stored unencrypted in `instance/emails.db`.

## Next steps

1. Run the evaluation with a live OpenAI model and compare it with the baseline.
2. Improve the prompt based on the mistakes it makes.
3. Let users write a reply by hand when AI processing fails.
4. Test on real, anonymized emails.

## How AI was used to build this

The code, tests, dataset and documentation were generated with Claude Code from the project
requirements.
