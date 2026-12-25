assert avec_reprises(lambda: 7) == 7
def panne():
    raise ConnectionError("coupé")
try:
    avec_reprises(panne)
except ConnectionError:
    pass
else:
    raise AssertionError("la panne a été cachée")
