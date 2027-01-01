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


def build_control_readiness(controls, requests, as_of=None):
    """Return one row per control with its latest request and readiness."""
    as_of = pd.Timestamp(as_of if as_of is not None else config.AS_OF_DATE)
    req = add_request_state(requests, as_of)

    # Latest request per control: latest due date, ties to the highest request_id.
    latest = (
        req.sort_values(["due_date", "request_id"], na_position="first")
        .groupby("control_id")
        .tail(1)
        .set_index("control_id")
    )

    # Approved evidence that is still in date on the as-of date.
    in_date = req[(req["state"] == config.APPROVED)
                  & (req["valid_until_date"] >= as_of)]
    valid_until = in_date.groupby("control_id")["valid_until_date"].max()

    pending = (req["state"] == config.AWAITING_REVIEW).groupby(req["control_id"]).sum()

    out = controls[["control_id", "title", "category", "owner",
                    "linked_risk_ids"]].copy()
    out["latest_request_id"] = out["control_id"].map(latest["request_id"])
    out["latest_state"] = out["control_id"].map(latest["state"])
    out["latest_csv_line"] = out["control_id"].map(latest["csv_line"])
    out["evidence_valid_until_date"] = valid_until.reindex(out["control_id"]).to_numpy()
    out["pending_review_count"] = out["control_id"].map(pending).fillna(0).astype(int)

    has_valid = out["evidence_valid_until_date"].notna()
    latest_bad = out["latest_state"].isin(
        [config.AWAITING_EVIDENCE, config.REJECTED])
    out["readiness"] = np.select(
        [~has_valid, latest_bad],
        [config.NOT_READY, config.AT_RISK],
        default=config.READY,
    )
    return out