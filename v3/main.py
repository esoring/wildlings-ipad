"""Wildlings 2.0: Shards of Rivalry.

Play on a computer:
    pip install pygame-ce
    python main.py

Build for the browser (Safari on iPad, or any modern browser):
    pip install pygbag
    python tools/build_web.py        (output: build/site/)
"""
import asyncio

from wildlings.game import Game


async def main():
    await Game().run()


asyncio.run(main())
