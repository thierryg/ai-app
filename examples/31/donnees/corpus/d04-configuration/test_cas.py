assert charger('{"port": 9000}')["port"] == 9000
try:
    charger('{"port": 9000')
except ValueError:
    pass
else:
    raise AssertionError("une configuration illisible a été acceptée")
