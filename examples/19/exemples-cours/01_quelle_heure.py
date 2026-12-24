"""« Tous les jours à 2 h 30 » : que se passe-t-il quand l'heure change ?"""
import datetime as dt
import zoneinfo

PARIS, UTC = zoneinfo.ZoneInfo("Europe/Paris"), dt.UTC


def passages(jour, heure, minute, zone):
    """Les instants de ce jour où l'horloge murale affiche heure:minute. On parcourt la journée minute par minute, comme le fait cron."""
    debut = dt.datetime(jour.year, jour.month, jour.day, tzinfo=zone).astimezone(UTC)
    instants = [debut + dt.timedelta(minutes=m) for m in range(25 * 60)]
    return [i for i in instants if (local := i.astimezone(zone)).date() == jour and (local.hour, local.minute) == (heure, minute)]


if __name__ == "__main__":
    for jour in (dt.date(2027, 3, 27), dt.date(2027, 3, 28), dt.date(2027, 10, 31)):
        a, b = passages(jour, 2, 30, PARIS), passages(jour, 2, 30, UTC)
        print(f"{jour}  2 h 30 à Paris : {len(a)} passage(s)   2 h 30 UTC : {len(b)} passage(s)")
