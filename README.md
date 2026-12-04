# notify

Librería mínima para que mis proyectos me avisen al chat privado de Telegram: sesión caducada, bot
detenido, errores. Solo usa la biblioteca estándar de Python y **nunca lanza excepciones**: si falta la
configuración o Telegram no responde, lo registra en el log y el programa sigue.

## Instalación

En local, para desarrollarla (los cambios se ven sin reinstalar):

```bash
pip install -e <ruta>/notify
```

En un servidor, o en el `requirements.txt` de cada proyecto, con la versión fija:

```
notify @ git+https://github.com/dagamdev/notify@v0.1.0
```

## Configuración

Hacen falta el token del bot de Telegram y el id del chat. Se buscan en este orden:

1. Variables de entorno `NOTIFY_TELEGRAM_TOKEN` y `NOTIFY_TELEGRAM_CHAT_ID` (servidores, Docker, systemd).
2. El archivo `~/.config/notify/.env` (u otro indicado en `NOTIFY_CONFIG`):

```
NOTIFY_TELEGRAM_TOKEN=<id>:<token>
NOTIFY_TELEGRAM_CHAT_ID=<chat_id>
# opcional: nombre con el que firma los avisos
NOTIFY_SOURCE=<nombre>
```

El token nunca va en el código ni en los repositorios.

## Uso

```python
from notify import notify, anotify

notify("La sesión caducó: copia una nueva")
notify("Sin conexión", key="offline", cooldown=1800)   # no repite el aviso en 30 min
await anotify("Bot detenido")                          # dentro de asyncio, sin bloquear
```

- `key` + `cooldown`: evita mandar el mismo aviso varias veces seguidas. Se guarda en
  `~/.cache/notify/cooldown.json`, así que también funciona si el programa se reinicia.
- `source`: quién avisa. Por defecto, el nombre del programa y el del equipo, en negrita al principio
  del mensaje.
- `silent=True`: llega sin sonido.
- Devuelve `True` si Telegram aceptó el mensaje.

Desde la terminal o desde otros lenguajes:

```bash
python -m notify "Copia de seguridad terminada" --key backup --cooldown 3600
```

```bash
python -m notify --check
```

## Licencia

MIT.
