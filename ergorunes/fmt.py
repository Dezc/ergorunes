"""Mise en forme des valeurs affichées."""


def format_chaos(value: float | None, unit: str = " c") -> str:
    """10.49 -> « 10,5 c » ; 0.454 -> « 0,45 c » ; None -> « ? »."""
    if value is None:
        return "?"
    text = f"{value:,.1f}" if value >= 1 else f"{value:.2f}"
    text = text.replace(",", "\u202f").replace(".", ",")
    return text + unit


def format_age(seconds: float | None) -> str:
    if seconds is None:
        return "aucun prix"
    minutes = int(seconds // 60)
    if minutes < 1:
        return "à l'instant"
    if minutes < 60:
        return f"il y a {minutes} min"
    hours = minutes // 60
    if hours < 48:
        return f"il y a {hours} h"
    return f"il y a {hours // 24} j"
