import itertools

from . import web

numeros, normal = itertools.count(1), web.Gestionnaire.do_POST


def do_POST(self):
    if next(numeros) % 5:
        return normal(self)
    self.rfile.read(int(self.headers.get("Content-Length", "0")))
    return self.probleme(500, "piege", "un cas oublié")


web.Gestionnaire.do_POST = do_POST
web.principal()
