#!/usr/bin/env python3
"""
Gera a versão web (WebAssembly via pygbag) em ../web/, pronta para o Netlify.

    pip install pygbag
    python tools/build_web.py

Passos: copia o jogo para uma pasta temporária, converte o áudio para .ogg (o navegador não
lida bem com .wav/.mp3 grandes), roda `pygbag --build` e copia o resultado para web/.
Requer ffmpeg no PATH.
"""
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.dirname(HERE)
REPO = os.path.dirname(PY)
STAGE = os.path.join(PY, ".web_stage", "sparty")          # o nome da pasta vira o nome do app
OUT = os.path.join(REPO, "web")

MAIN = '''import asyncio

from ssb.game import Game


async def main():
    await Game().run_async()


asyncio.run(main())
'''


def sh(*cmd, **kw):
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def main():
    shutil.rmtree(os.path.dirname(STAGE), ignore_errors=True)
    os.makedirs(STAGE)
    shutil.copytree(os.path.join(PY, "ssb"), os.path.join(STAGE, "ssb"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    for sub in ("sprites", "levels", "fonts"):
        shutil.copytree(os.path.join(PY, "assets", sub), os.path.join(STAGE, "assets", sub))
    os.makedirs(os.path.join(STAGE, "assets", "audio"))
    for f in glob.glob(os.path.join(PY, "assets", "audio", "*")):
        name = os.path.splitext(os.path.basename(f))[0] + ".ogg"
        sh("ffmpeg", "-y", "-loglevel", "error", "-i", f, "-ac", "1", "-c:a", "libvorbis", "-q:a", "2",
           os.path.join(STAGE, "assets", "audio", name))
    open(os.path.join(STAGE, "main.py"), "w").write(MAIN)
    shutil.copy(os.path.join(PY, "assets", "sprites", "SpartyIconNoBackground.png"),
                os.path.join(STAGE, "favicon.png"))
    sh(sys.executable, "-m", "pygbag", "--build", "--title", "Super Sparty Bros.", STAGE)
    built = os.path.join(STAGE, "build", "web")
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(built, OUT)
    shutil.rmtree(os.path.dirname(STAGE))
    print("pronto:", OUT, "-", sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs) // 1024, "KB")


if __name__ == "__main__":
    main()
