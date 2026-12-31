"""Disegna le carte di un set in parallelo e ne fa un foglio da controllare.

    uv run --no-project --with pillow blender/cards/make.py VER <cartella> 1-40 51 97
    uv run --no-project --with pillow blender/cards/make.py VER <cartella> 1-120 --save

Scrive `<cartella>/NNN.png` e `<cartella>/foglio_*.png` (24 carte l'uno). Con `--save` non disegna: porta
le carte già disegnate in `assets/cards/set_<sigla>/`, con i `.import`. BLENDER dice dov'è Blender.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
# più di così il computer rallenta e non si guadagna tempo
WORKERS = 3
COLUMNS, WIDTH, HEIGHT = 6, 330, 462


def draw(code, folder, number):
    run = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", f"{HERE}/set_{code.lower()}.py", "--", folder, str(number)],
                         capture_output=True, text=True, encoding="utf8", errors="replace")
    if f"FATTO {number}\n" not in run.stdout:
        print(f"== {number} NON DISEGNATA\n" + "\n".join((run.stdout + run.stderr).strip().splitlines()[-12:]))


def sheet(folder, numbers, path):
    rows = -(-len(numbers) // COLUMNS)
    page = Image.new("RGB", (COLUMNS * WIDTH, rows * HEIGHT), "#3a3644")
    for i, number in enumerate(numbers):
        at = (i % COLUMNS * WIDTH, i // COLUMNS * HEIGHT)
        file = f"{folder}/{number:03d}.png"
        if os.path.exists(file):
            page.paste(Image.open(file).convert("RGB").resize((WIDTH - 6, HEIGHT - 6), Image.LANCZOS), at)
        ImageDraw.Draw(page).text((at[0] + 6, at[1] + 4), str(number), fill="red")
    page.save(path)
    print(path)


def save(code, folder, numbers):
    target = os.path.join(HERE, "..", "..", "assets", "cards", f"set_{code.lower()}")
    os.makedirs(target, exist_ok=True)
    subprocess.run([sys.executable, f"{HERE}/finish.py", folder, target, *map(str, numbers)], check=True)
    # stesse impostazioni di 001.webp del set base; uid e percorsi li mette Godot all'import
    with open(os.path.join(HERE, "..", "..", "assets", "cards", "set_con", "001.webp.import"), encoding="utf8") as model:
        lines = [q for q in model if not q.startswith(("uid=", "path=", "dest_files="))]
    for name in os.listdir(target):
        if name.endswith(".webp") and not os.path.exists(f"{target}/{name}.import"):
            with open(f"{target}/{name}.import", "w", encoding="utf8", newline="\n") as out:
                out.write("".join(lines).replace("set_con/001.webp", f"set_{code.lower()}/{name}"))


if __name__ == "__main__":
    code, folder, *rest = [a for a in sys.argv[1:] if a != "--save"]
    folder = os.path.abspath(folder)
    os.makedirs(folder, exist_ok=True)
    wanted = []
    for part in rest:
        a, _, b = part.partition("-")
        wanted += range(int(a), int(b or a) + 1)
    if "--save" in sys.argv:
        save(code, folder, wanted)
    else:
        with ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(lambda n: draw(code, folder, n), wanted))
        for i in range(0, len(wanted), 24):
            sheet(folder, wanted[i:i + 24], f"{folder}/foglio_{wanted[i]:03d}.png")
