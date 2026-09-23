"""Holiday calendar shared by the data generator and anomaly detector."""

from datetime import date

# Approximate list of Maharashtra public holidays in the data window. Normal
# business transactions are not dated on these days or on Sundays.
PUBLIC_HOLIDAYS = {
    date(2024, 10, 2), date(2024, 10, 12), date(2024, 11, 1), date(2024, 11, 15),
    date(2024, 12, 25), date(2025, 1, 26), date(2025, 2, 19), date(2025, 3, 14),
    date(2025, 3, 30), date(2025, 5, 1), date(2025, 8, 15), date(2025, 8, 27),
    date(2025, 10, 2), date(2025, 10, 21), date(2025, 10, 22), date(2025, 11, 5),
    date(2025, 12, 25), date(2026, 1, 26), date(2026, 2, 19), date(2026, 3, 4),
    date(2026, 3, 19), date(2026, 5, 1), date(2026, 8, 15), date(2026, 9, 14),
}
