"""Derive request states and control readiness from the loaded data.

States are never stored in the CSVs. They are computed here from the review
outcome and dates, so contradictory data is reported by the checks instead
of being silently trusted.
"""

import numpy as np
import pandas as pd

from src import config


def add_request_state(requests, as_of=None):
    """Return a copy of the requests with a 'state' column.

    Precedence: review outcome first, then submission, then due date.
    """
    as_of = pd.Timestamp(as_of if as_of is not None else config.AS_OF_DATE)
    df = requests.copy()
    outcome = df["review_outcome"].fillna("")

    conditions = [
        outcome == "Approved",
        outcome == "Rejected",
        df["submitted_date"].notna(),
        df["due_date"] < as_of,
    ]
    choices = [
        config.APPROVED,
        config.REJECTED,
        config.AWAITING_REVIEW,
        config.AWAITING_EVIDENCE,
    ]
    df["state"] = np.select(conditions, choices, default=config.NOT_YET_DUE)
    return df