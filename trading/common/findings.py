"""Verdict rule, test counter and notes output shared by every round's analysis."""

from pathlib import Path

Result = tuple[float, float]  # (effect, t-stat) from one Half

START, END = "<!-- analysis:start -->", "<!-- analysis:end -->"


def holds(in_sample: Result, held_out: Result) -> bool:
    """Same nonzero sign in both Halves, |t| >= 2 in each, larger effect <= 2x the smaller."""
    (a, ta), (b, tb) = in_sample, held_out
    return a * b > 0 and min(abs(ta), abs(tb)) >= 2 and max(abs(a), abs(b)) <= 2 * min(abs(a), abs(b))


class Findings:
    """Every test run, passing or failing; len() is the test count."""

    def __init__(self) -> None:
        self.rows: list[tuple[str, Result, Result, bool]] = []

    def __len__(self) -> int:
        return len(self.rows)

    def record(self, name: str, in_sample: Result, held_out: Result) -> bool:
        ok = holds(in_sample, held_out)
        self.rows.append((name, in_sample, held_out, ok))
        return ok

    def markdown(self) -> str:
        lines = [
            f"Tests run: {len(self)}, holding: {sum(r[3] for r in self.rows)}",
            "",
            "| test | in-sample effect | in-sample t | held-out effect | held-out t | verdict |",
            "|---|---|---|---|---|---|",
        ]
        for name, (a, ta), (b, tb), ok in self.rows:
            lines.append(f"| {name} | {a:.4g} | {ta:.2f} | {b:.4g} | {tb:.2f} | {'holds' if ok else 'does not hold'} |")
        return "\n".join(lines)

    def write(self, notes: Path, body: str = "") -> None:
        """Put body plus the findings table between the analysis markers, replacing the last run's block."""
        block = f"{START}\n## Analysis (generated)\n\n{body}{self.markdown()}\n{END}"
        text = notes.read_text() if notes.exists() else ""
        if START in text and END in text:
            head, rest = text.split(START, 1)
            text = head + block + rest.split(END, 1)[1]
        else:
            text = (text.rstrip() + "\n\n" if text.strip() else "") + block + "\n"
        notes.write_text(text)
