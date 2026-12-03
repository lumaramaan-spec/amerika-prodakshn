"""Tayyor dastur kirish nuqtasi (.exe). Ikki marta bosilsa — yangi loyihalarni montaj qiladi;
papka sudrab tashlansa — o'sha loyihani."""
import sys

from amerika.cli import main

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or not args[0] in ("sozla", "avto", "tahlil", "render", "tasdiq", "uslublar"):
        args = ["avto", *args]
    try:
        main(args)
    except SystemExit as e:
        if e.code not in (None, 0):
            print(e.code)
    except Exception as e:  # oyna darrov yopilib qolmasin
        print("XATO:", e)
    try:
        input("\nTugadi. Yopish uchun Enter bosing...")
    except (EOFError, RuntimeError):
        pass
