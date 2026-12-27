"""Dates of the character's diary. The entries live in memory.json and are read on the page (app/)."""
from datetime import datetime,timedelta
def today(): return f'{datetime.now()-timedelta(hours=5):%Y-%m-%d}'      # staying up late counts as the same day
MONTHS='January February March April May June July August September October November December'.split()
DAYS='Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
def date_text(d): f=datetime.strptime(d,'%Y-%m-%d');return f'{DAYS[f.weekday()]}, {f.day} {MONTHS[f.month-1]} {f.year}'
