"""Le même message, dans plusieurs langues et avec plusieurs tokeniseurs."""
import tiktoken

MESSAGE = {
    "anglais": "The server does not answer. Please restart the service and check the logs.",
    "français": "Le serveur ne répond pas. Veuillez redémarrer le service et vérifier les journaux.",
    "allemand": "Der Server antwortet nicht. Bitte starten Sie den Dienst neu und prüfen Sie die Protokolle.",
    "arabe": "الخادم لا يستجيب. يرجى إعادة تشغيل الخدمة والتحقق من السجلات.",
    "japonais": "サーバーが応答しません。サービスを再起動し、ログを確認してください。",
}

if __name__ == "__main__":
    codeurs = {n: tiktoken.get_encoding(n) for n in ("gpt2", "cl100k_base", "o200k_base")}
    print(f"{'langue':<10}{'lettres':>8}{'octets':>8}" + "".join(f"{n:>13}" for n in codeurs) + f"{'coût relatif':>14}")
    for langue, texte in MESSAGE.items():
        nombres = [len(c.encode(texte)) for c in codeurs.values()]
        reference = len(codeurs["o200k_base"].encode(MESSAGE["anglais"]))
        print(f"{langue:<10}{len(texte):>8}{len(texte.encode()):>8}" + "".join(f"{n:>13}" for n in nombres)
              + f"{nombres[-1] / reference:>13.1f}×")
    print("\n« redémarrer » vu par chaque tokeniseur")
    for nom, codeur in codeurs.items():
        print(f"  {nom:<13}", [codeur.decode_single_token_bytes(j).decode("utf-8", "replace") for j in codeur.encode("redémarrer")])
