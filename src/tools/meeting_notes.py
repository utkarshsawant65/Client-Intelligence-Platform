"""Meeting notes, newest first. Notes are CLAIMS made by people, not facts: they never override structured data."""
from datetime import date

import pandas as pd

from src.config import AS_OF, NOTE_STALE_DAYS
from src.db import Data
from src.models import ToolResult
from src.tools.common import day, fact

TOOL = "meeting_notes"



def get_meeting_notes(client_id: str, data: Data, as_of: date = AS_OF, call_n: int = 1,
                      query: str | None = None) -> ToolResult:
    n = data.notes[data.notes["client_id"] == client_id].sort_values("meeting_date", ascending=False)
    if query:
        n = n[n["body"].fillna("").str.contains(query, case=False) | n["title"].fillna("").str.contains(query, case=False)]
    call_id = f"{TOOL}#{call_n}"
    if n.empty:
        return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, none_found=True,
                          facts=[fact("note_count", "Meeting notes found", 0, "0", [])],
                          note="No meeting notes found for this client.")
    today = pd.Timestamp(as_of)
    notes, facts = [], [fact("note_count", "Meeting notes found", len(n), f"{len(n)}", [f"note:{i}" for i in n["note_id"]])]
    for r in n.itertuples():
        age = (today - r.meeting_date).days
        facts.append(fact(f"{r.note_id}.date", f"Date of note {r.note_id}", day(r.meeting_date),
                          f"{day(r.meeting_date)} ({age} days ago)", [f"note:{r.note_id}"]))
        body = r.body if isinstance(r.body, str) else ""
        notes.append({"note_id": r.note_id, "date": day(r.meeting_date), "age_days": age, "author": r.author,
                      "title": r.title, "body": body, "empty": not body.strip(), "stale": age > NOTE_STALE_DAYS})
    return ToolResult(tool=TOOL, call_id=call_id, client_id=client_id, facts=facts,
                      source_ids=[f"note:{x['note_id']}" for x in notes], data={"notes": notes})
