# Two-minute demo script

**Before recording:** set `AI_MODE=openai`, run the evaluation, and analyze both emails once to check
the results. Keep `.env` off screen.

**0:00 - Problem (15 s).** Show the dashboard.
> "Marketing teams get many creator replies. This app sorts them and drafts answers, but a person
> always makes the final decision."

**0:15 - Simple email (30 s).** Click *Use a sample*, then *Analyze email*.
> "The model returns structured JSON: category, sender, intent, details and a draft reply. My code
> validates every field before using it."

**0:45 - Risky email (35 s).** Paste:

    From: Jo Park <jo@example.com>

    The campaign sounds fun, but what is the budget? I might be interested if the rate is right.

> "This one needs a human. I don't show a confidence percentage, because model confidence isn't
> calibrated. Instead, code checks for things like invented numbers and blanks only a person can fill."

Try to approve it with a blank still in the reply, then fill it in and approve.
> "Approving doesn't send anything. The app has no code for sending email."

**1:20 - Quality (25 s).** Open the Quality page. Read out your real numbers.
> "I measured accuracy, invalid JSON and review rate on 25 labeled emails. It's a small, synthetic set,
> so it's a starting point. Here is one mistake, and why I think it happened."

**1:45 - Engineering (15 s).** Show `python -m pytest` passing.
> "Tests use a fake AI, so they're free and repeatable. Next, I'd evaluate on real, anonymized emails."

## Questions to prepare for

- **Why validate if OpenAI enforces the schema?** Answers can be cut off, and valid JSON can hold wrong facts.
- **What about prompt injection?** The prompt treats the email as data, suspicious wording is flagged,
  and the model can't take actions. This reduces the risk but doesn't remove it.
- **Why SQLite?** One user, no server to set up. A multi-user version would need a login and probably PostgreSQL.
