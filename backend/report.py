"""Builds a stand-alone HTML report that can be opened, printed or emailed."""

from html import escape

STYLE = """
body{font-family:Segoe UI,Arial,sans-serif;max-width:860px;margin:32px auto;padding:0 20px;color:#12324a;line-height:1.5}
h1{color:#0369a1;margin-bottom:0}h2{margin-top:32px;border-bottom:3px solid #fde047;padding-bottom:4px}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:8px;border-bottom:1px solid #dbeafe;vertical-align:top}
th{background:#e0f2fe}.note{background:#fef9c3;padding:10px 14px;border-radius:8px}
"""


def make_table(headers, rows):
    """Everything is escaped, because comments could contain HTML code."""
    head = "".join(f"<th>{escape(str(header))}</th>" for header in headers)
    body = ""
    for row in rows:
        body += "<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>"
    return f"<table><tr>{head}</tr>{body}</table>"


def build_report(result):
    overview = result["overview"]
    parts = [
        f"<h1>TextLens report</h1><p>{escape(result['file_name'])} · {escape(result['created'])}</p>"
    ]
    for notice in result["notices"]:
        parts.append(f'<p class="note">{escape(notice)}</p>')

    if result["summary"]:
        parts.append(f"<h2>Summary</h2><p>{escape(result['summary']['text'])}</p><ul>")
        parts.extend(f"<li>{escape(action)}</li>" for action in result["summary"]["actions"])
        parts.append("</ul>")

    parts.append("<h2>Sentiment</h2>")
    parts.append(make_table(
        ["Sentiment", "Comments", "Share"],
        [(label.capitalize(), f"{values['count']:,}", f"{values['percent']}%")
         for label, values in overview["sentiment"].items()],
    ))

    if result["topics"]:
        parts.append("<h2>Topics</h2>")
        parts.append(make_table(
            ["Topic", "Comments", "Share", "Negative", "Keywords"],
            [(t["name"], f"{t['size']:,}", f"{t['percent']}%",
              f"{t['sentiment']['negative']['percent']}%", ", ".join(t["keywords"]))
             for t in result["topics"]],
        ))

    parts.append("<h2>Red flags</h2><p>Flags are risk signals, not proof. Please check them by hand.</p>")
    counts = result["flags"]["counts"]
    parts.append(make_table(
        ["Flag", "Comments"],
        [("Exact duplicate", counts["exact_duplicate"]), ("Near-duplicate", counts["near_duplicate"]),
         ("Abusive", counts["abusive"]), ("Suspicious burst", counts["burst"])],
    ))
    examples = [
        (f"#{e['row']}", e["text"][:300], e["reason"])
        for group in result["flags"]["examples"].values() for e in group[:3]
    ]
    if examples:
        parts.append(make_table(["Comment", "Text", "Reason"], examples))

    if result["comparison"]:
        parts.append("<h2>Comparison</h2>")
        parts.append(make_table(
            ["Group", "Comments", "Negative", "Typical words"],
            [(g["name"], f"{g['count']:,}", f"{g['sentiment']['negative']['percent']}%",
              ", ".join(g["keywords"])) for g in result["comparison"]],
        ))

    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>TextLens report</title>'
        f"<style>{STYLE}</style></head><body>{''.join(parts)}</body></html>"
    )
