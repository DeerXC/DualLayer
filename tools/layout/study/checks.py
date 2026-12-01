"""checks.py - the one way the study counts what passes and what fails.

    check = Report()
    check(len(places) > 3, "the plan has more than three places")
    ...
    check.failed        the texts of what failed, in order
    check.total         how many checks were made
"""


class Report:
    """A callable that records a check: `report(ok, what)` counts it and keeps `what` when `ok` is false."""

    def __init__(self):
        self.failed = []
        self.total = 0

    def __call__(self, ok, what):
        self.total += 1
        if not ok:
            self.failed.append(what)
        return bool(ok)
