# Uso desde la terminal o desde otros lenguajes:  python -m notify "mensaje" [--key k] [--cooldown s]
import argparse
import logging
import sys

from . import configured, notify


def main() -> int:
    p = argparse.ArgumentParser(prog="notify", description="Manda un aviso al chat privado de Telegram.")
    p.add_argument("text", nargs="?", help="mensaje (si se omite, se lee de la entrada estándar)")
    p.add_argument("--key", help="clave para no repetir el aviso durante --cooldown segundos")
    p.add_argument("--cooldown", type=float, default=600)
    p.add_argument("--source", help="quién avisa (por defecto, NOTIFY_SOURCE o el equipo)")
    p.add_argument("--silent", action="store_true", help="sin sonido")
    p.add_argument("--check", action="store_true", help="solo comprueba si hay configuración")
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if args.check:
        print("configurado" if configured() else "sin configurar")
        return 0 if configured() else 1
    text = args.text if args.text is not None else sys.stdin.read().strip()
    if not text:
        p.error("falta el mensaje")
    return 0 if notify(text, key=args.key, cooldown=args.cooldown, source=args.source,
                       silent=args.silent) else 1


if __name__ == "__main__":
    sys.exit(main())
