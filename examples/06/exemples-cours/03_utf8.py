"""Un accent coupé entre deux paquets : trois façons de décoder."""
import codecs

octets = "Échec réseau 😀".encode()
paquets = [octets[i:i + 3] for i in range(0, len(octets), 3)]
print(len(octets), "octets, en paquets de 3 :", paquets[2:4], "…")

print("paquet par paquet, erreurs remplacées :", "".join(p.decode(errors="replace") for p in paquets))
print("paquet par paquet, erreurs ignorées   :", "".join(p.decode(errors="ignore") for p in paquets))
decodeur = codecs.getincrementaldecoder("utf-8")()
print("décodeur qui garde le reste           :", "".join(map(decodeur.decode, paquets)))
