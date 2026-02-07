import asyncio
from playwright.async_api import async_playwright
import os
import sys

async def verify():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        url = "http://localhost:5000"
        try:
            await page.goto(url)
            print(f"Loaded {url}")

            # Check for canvas
            canvas = await page.query_selector("#tetris-canvas")
            if canvas:
                print("Tetris canvas found.")
            else:
                print("Tetris canvas NOT found.")
                sys.exit(1)

            # Check for score
            score = await page.inner_text("#score")
            print(f"Current score: {score}")

            # Take screenshot
            await page.screenshot(path="tetris_verification.png")
            print("Screenshot saved to tetris_verification.png")

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(verify())
