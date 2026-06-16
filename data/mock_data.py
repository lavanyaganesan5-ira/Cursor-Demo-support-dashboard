"""Deterministic mock support metrics for the Streamlit dashboard."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

CATEGORIES = ["Bug", "Feature Request", "Billing", "Onboarding", "Account"]


def generate_mock_data(days: int = 30, seed: int = 42) -> pd.DataFrame:
    """Create realistic support ticket metrics for the last ``days`` days."""
    rng = np.random.default_rng(seed)
    end_date = date.today()
    dates = [end_date - timedelta(days=offset) for offset in range(days - 1, -1, -1)]

    category_weights = np.array([0.36, 0.22, 0.16, 0.14, 0.12])
    base_volume = np.linspace(78, 112, days)
    weekday_adjustment = np.array([1.08 if day.weekday() < 5 else 0.72 for day in dates])
    noise = rng.normal(0, 7, days)
    tickets = np.maximum(28, np.round(base_volume * weekday_adjustment + noise)).astype(int)

    rows = []
    open_backlog = 128

    for index, current_date in enumerate(dates):
        day_categories = rng.multinomial(tickets[index], category_weights)
        resolved = int(
            min(
                open_backlog + tickets[index],
                max(20, round(tickets[index] * rng.uniform(0.82, 1.08))),
            )
        )
        open_backlog = max(0, open_backlog + tickets[index] - resolved)

        for category, category_count in zip(CATEGORIES, day_categories):
            response_baseline = {
                "Bug": 3.3,
                "Feature Request": 4.1,
                "Billing": 2.4,
                "Onboarding": 2.8,
                "Account": 2.1,
            }[category]
            category_response = max(
                0.7,
                response_baseline
                + rng.normal(0, 0.35)
                + (0.35 if current_date.weekday() >= 5 else 0),
            )
            category_csat = np.clip(
                4.45
                - (category_response - 2.5) * 0.16
                + rng.normal(0, 0.12)
                - (0.12 if category == "Bug" else 0),
                3.35,
                4.9,
            )

            rows.append(
                {
                    "date": pd.Timestamp(current_date),
                    "category": category,
                    "tickets": int(category_count),
                    "resolved": int(round(resolved * (category_count / tickets[index]))),
                    "first_response_hours": round(float(category_response), 2),
                    "csat": round(float(category_csat), 2),
                    "open_backlog": int(open_backlog),
                }
            )

    return pd.DataFrame(rows)
