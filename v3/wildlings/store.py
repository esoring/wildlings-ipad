"""Small text storage: files next to the game, or the browser's localStorage in the web build."""
import os
import sys

WEB = sys.platform == "emscripten"
PREFIX = "wildlings3_"
FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saves")
memory = {}              # last resort when the browser blocks its storage
problem = ""


def _web():
    import platform      # pygbag exposes the JavaScript window here
    return platform.window.localStorage


def _path(key):
    return os.path.join(FOLDER, key + ".json")


def load(key):
    if WEB:
        try:
            v = _web().getItem(PREFIX + key)
            if v:
                return str(v)
        except Exception:
            pass
        return memory.get(key)
    try:
        with open(_path(key), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return memory.get(key)


def save(key, value):
    """Returns False when it could only be kept for this visit."""
    global problem
    memory[key] = value
    try:
        if WEB:
            _web().setItem(PREFIX + key, value)
        else:
            os.makedirs(FOLDER, exist_ok=True)
            tmp = _path(key) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(value)
            os.replace(tmp, _path(key))
        problem = ""
        return True
    except Exception as e:
        problem = str(e)
        return False


def delete(key):
    memory.pop(key, None)
    try:
        if WEB:
            _web().removeItem(PREFIX + key)
        else:
            os.remove(_path(key))
    except Exception:
        pass


def keep(name, text):
    """Browser only: the page offers the text as a file (tools/web/page.html)."""
    import platform
    platform.window.wlKeep(name, text)


def ask_file():
    """Browser only: the page lets the player pick a file; fetched() gets it."""
    import platform
    platform.window.wlFetch()


def fetched():
    """The text of the picked file, once; "" while there is none."""
    import platform
    t = str(platform.window.wlFile or "")
    if t:
        platform.window.wlFile = ""
    return t


def available():
    """Can anything be stored here at all?"""
    ok = save("probe", "1")
    delete("probe")
    return ok
