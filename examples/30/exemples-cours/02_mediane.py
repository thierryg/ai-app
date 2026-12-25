"""Quatre lundis à 11 h, dont un jour de panne. Qu'est-ce qui est « normal » lundi prochain ?"""
import statistics as st

lundis = [100, 104, 98, 480]
moyenne, ecart_type = st.fmean(lundis), st.pstdev(lundis)
mediane = st.median(lundis)
habituel = 1.4826 * st.median([abs(x - mediane) for x in lundis])

print(f"moyenne {moyenne:.0f}, écart-type {ecart_type:.0f}")
print(f"médiane {mediane:.0f}, écart habituel {habituel:.1f}")
for mesure in (105, 300):
    print(f"mesure {mesure} : à {abs(mesure - moyenne) / ecart_type:4.1f} écarts-types de la moyenne, à {abs(mesure - mediane) / habituel:4.1f} écarts habituels de la médiane")
