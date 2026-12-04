"""Email drafts for a professor (RES-91).

We never send email: the student opens the draft in their own account. The LLM
only sees the student's profile and the prof's OpenAlex facts (name, title,
topics, recent paper titles). With no OPENROUTER_API_KEY, or if the call fails,
the student gets a plain template draft instead of an error.
"""

import os

import httpx

URL = "https://openrouter.ai/api/v1/chat/completions"
# Free models come and go. OpenRouter tries them in order; override with a
# comma-separated OPENROUTER_MODELS in .env (see openrouter.ai/models?q=free).
DEFAULT_MODELS = (
    "nvidia/nemotron-3-ultra-550b-a55b:free,google/gemma-4-31b-it:free,openrouter/free"
)
TIMEOUT = 25
LOOKING_FOR = {
    "URA": "an Undergraduate Research Award (URA) project",
    "RA": "a research assistant position",
    "directed_studies": "a directed studies course",
}

RULES = """You write a short first email from a UBC undergraduate to a professor.
Rules:
- About 150 words. Polite, specific, plain language. No flattery.
- Mention exactly one real topic or paper from the professor facts below, ideally
  one that connects to the student's interests.
- Use only the facts given. Never invent anything about the professor or the
  student (no courses, grades, projects or experience that are not listed).
- Ask whether they would be open to a short chat about research opportunities.
- Sign with the student's name.
Reply with the subject on the first line as "Subject: ...", then a blank line,
then the email body. Nothing else."""


def _papers(prof: dict, n: int = 3) -> list[str]:
    """Most recent paper titles first."""
    papers = sorted(
        prof.get("papers") or [], key=lambda p: p.get("year") or 0, reverse=True
    )
    return [p["title"] for p in papers if p.get("title")][:n]


def _greeting(prof: dict) -> str:
    if "Professor" in (prof.get("title") or ""):
        return f"Professor {prof['full_name'].split()[-1]}"
    return prof["full_name"]


def _looking_for(profile: dict) -> str:
    return " or ".join(LOOKING_FOR[x] for x in profile.get("looking_for") or [])


def facts(profile: dict, prof: dict) -> str:
    """The only things the LLM gets to see."""
    student = {
        "Name": profile.get("full_name"),
        "Year": profile.get("year"),
        "Program": profile.get("program"),
        "Interests": ", ".join(profile.get("interests") or []),
        "Skills": ", ".join(profile.get("skills") or []),
        "Looking for": _looking_for(profile),
    }
    professor = {
        "Name": prof["full_name"],
        "Title": prof.get("title"),
        "Greeting": _greeting(prof),
        "Research topics": ", ".join((prof.get("topics") or [])[:5]),
        "Recent papers": "; ".join(f'"{t}"' for t in _papers(prof)),
    }

    def block(d: dict) -> str:
        return "\n".join(f"- {k}: {v}" for k, v in d.items() if v)

    return f"Student:\n{block(student)}\n\nProfessor:\n{block(professor)}"


def template(profile: dict, prof: dict) -> dict:
    name = profile.get("full_name") or "[your name]"
    year = profile.get("year")
    who = " ".join(
        x for x in (f"a year {year}" if year else "a", profile.get("program")) if x
    )
    interests = " and ".join(profile.get("interests") or []) or "[your interests]"
    hook = "".join(
        f', and I would love to learn more about your work on "{t}"'
        for t in _papers(prof, 1)
    )
    want = _looking_for(profile)
    body = "\n".join(
        [
            f"Dear {_greeting(prof)},",
            "",
            f"My name is {name}, {who} student at UBC. "
            f"I am interested in {interests}{hook}.",
            "",
            "Would you be open to a short chat about research opportunities in your "
            "group" + (f", for example {want}?" if want else "?"),
            "",
            "Thank you for your time,",
            name,
        ]
    )
    topic = (profile.get("interests") or prof.get("topics") or ["your research"])[0]
    return {"subject": f"Undergraduate research inquiry: {topic}", "body": body}


def _parse(text: str) -> dict | None:
    head, _, body = text.strip().partition("\n")
    if not head.lower().startswith("subject:") or not body.strip():
        return None
    return {"subject": head.split(":", 1)[1].strip(), "body": body.strip()}


def generate(profile: dict, prof: dict, post=httpx.post) -> dict:
    """{to, subject, body}. Falls back to the template on any LLM problem."""
    draft = template(profile, prof)
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        models = os.environ.get("OPENROUTER_MODELS", DEFAULT_MODELS).split(",")
        try:
            resp = post(
                URL,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "models": [m.strip() for m in models if m.strip()],
                    "messages": [
                        {"role": "system", "content": RULES},
                        {"role": "user", "content": facts(profile, prof)},
                    ],
                    "temperature": 0.4,
                    # reasoning models otherwise spend the budget thinking and
                    # return no text
                    "reasoning": {"enabled": False},
                    "max_tokens": 1500,
                },
                timeout=TIMEOUT,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"] or ""
            draft = _parse(text) or draft
        except httpx.HTTPError, KeyError, IndexError, TypeError, ValueError:
            pass  # template draft, the student can still edit and send it
    return {"to": prof.get("email"), **draft}
