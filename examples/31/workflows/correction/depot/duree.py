def en_minutes(texte):
    """« 2h05 » donne 125."""
    heures, minutes = texte.split("h")
    return int(heures) * 60 + int(minutes or 0)


def en_texte(minutes):
    """125 donne « 2h05 »."""
    return f"{minutes // 60}h{minutes % 60:02}"
