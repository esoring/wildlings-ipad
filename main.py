"""Wildlings: Shards of Rivalry - browser / iPad edition.

Play on a computer:
    pip install pygame-ce
    python main.py

Build for the browser (Safari on iPad, or any modern browser):
    pip install pygbag
    pygbag --build .        (output: build/web/)
"""
import asyncio

from wildlings.game import Game


async def main():
    await Game().run()


asyncio.run(main())
