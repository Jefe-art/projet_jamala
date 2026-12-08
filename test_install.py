from playwright.sync_api import sync_playwright
from rich.console import Console

console = Console()
console.print("[bold green]OK - Rich fonctionne[/bold green]")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    page.goto("https://example.com")
    console.print(f"[bold green]OK - Playwright + Chromium[/bold green] - titre : {page.title()}")
    browser.close()