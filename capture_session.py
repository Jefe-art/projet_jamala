"""
capture_session.py — Capture des sessions Instagram et TikTok.

A lancer UNE SEULE FOIS avant la premiere utilisation du projet.

Ce script ouvre un navigateur Chromium visible, te laisse te connecter
manuellement a Instagram puis a TikTok (identifiants, 2FA, CAPTCHA...),
puis sauvegarde les cookies de session dans :
    - auth_instagram.json
    - auth_tiktok.json

Ces fichiers seront reutilises ensuite par simulation.py pour eviter
tout re-login.

AVERTISSEMENT : projet strictement pedagogique.
Instagram (Meta) et TikTok interdisent l'automatisation dans leurs CGU.
Utilise un COMPTE DEDIE, jamais ton compte personnel principal.
"""

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeoutError
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

console = Console()

# Dossier du script (pour sauvegarder les JSON au bon endroit)
DOSSIER = Path(__file__).parent
AUTH_IG = DOSSIER / "auth_instagram.json"
AUTH_TT = DOSSIER / "auth_tiktok.json"


def afficher_banniere():
    """Affiche l'entete du script."""
    console.print(Panel.fit(
        "[bold cyan]CAPTURE DE SESSION — Instagram & TikTok[/bold cyan]\n"
        "[dim]A lancer une seule fois avant la premiere utilisation[/dim]",
        border_style="cyan"
    ))


def afficher_avertissement():
    """Rappelle les avertissements de securite."""
    console.print(Panel(
        "[bold yellow]AVERTISSEMENT[/bold yellow]\n"
        "- Instagram (Meta) et TikTok interdisent l'automatisation (CGU).\n"
        "- Un compte automatise risque : blocage, verification, bannissement.\n"
        "- [bold red]Utilise un COMPTE DEDIE, jamais ton compte personnel.[/bold red]\n"
        "- Projet strictement pedagogique.",
        border_style="yellow",
        title="Securite"
    ))


def capturer_reseau(playwright, nom_reseau, url_connexion, chemin_sauvegarde):
    """
    Ouvre un navigateur, laisse l'utilisateur se connecter, sauvegarde les cookies.

    - nom_reseau : "Instagram" ou "TikTok" (pour l'affichage)
    - url_connexion : URL de la page de login
    - chemin_sauvegarde : fichier JSON ou stocker la session
    """
    console.rule(f"[bold]{nom_reseau}[/bold]")

    # Lancement du navigateur en mode VISIBLE (headless=False)
    browser = playwright.chromium.launch(headless=False)

    # Contexte persistant : les cookies y seront stockes
    context = browser.new_context()

    # Nouvel onglet + navigation vers la page de connexion
    page = context.new_page()
    try:
        page.goto(url_connexion, timeout=30000)
    except PWTimeoutError:
        console.print(f"[yellow]Delai depasse sur {url_connexion}, continue quand meme.[/yellow]")

    console.print(Panel(
        f"1. Connecte-toi a [bold]{nom_reseau}[/bold] dans la fenetre Chromium.\n"
        f"2. Fais face aux CAPTCHA / 2FA si necessaire.\n"
        f"3. Une fois connecte et sur ton fil d'actualite, reviens ici.\n\n"
        f"[bold green]Appuie sur ENTREE dans ce CMD quand tu es connecte.[/bold green]",
        title=f"Connexion {nom_reseau}",
        border_style="green"
    ))

    # On attend que l'utilisateur appuie sur Entree
    input()

    # Sauvegarde des cookies de session dans le fichier JSON
    context.storage_state(path=str(chemin_sauvegarde))
    console.print(f"[bold green]OK - Session {nom_reseau} sauvegardee dans {chemin_sauvegarde.name}[/bold green]")

    # Fermeture propre
    context.close()
    browser.close()


def main():
    afficher_banniere()
    afficher_avertissement()

    # On demande quoi capturer
    faire_ig = Confirm.ask("Capturer la session Instagram ?", default=True)
    faire_tt = Confirm.ask("Capturer la session TikTok ?", default=True)

    if not faire_ig and not faire_tt:
        console.print("[yellow]Rien a faire, fin du script.[/yellow]")
        return 0

    try:
        with sync_playwright() as p:
            if faire_ig:
                capturer_reseau(
                    p, "Instagram",
                    "https://www.instagram.com/accounts/login/",
                    AUTH_IG
                )
            if faire_tt:
                capturer_reseau(
                    p, "TikTok",
                    "https://www.tiktok.com/login",
                    AUTH_TT
                )
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrompu par l'utilisateur.[/yellow]")
        return 1
    except Exception as e:
        console.print(f"[bold red]ERREUR : {type(e).__name__} — {e}[/bold red]")
        return 1

    # Verification finale
    console.rule("[bold green]Termine[/bold green]")
    if AUTH_IG.exists():
        console.print(f"[green]OK - {AUTH_IG.name} cree[/green]")
    else:
        console.print(f"[yellow]Note - {AUTH_IG.name} absent[/yellow]")

    if AUTH_TT.exists():
        console.print(f"[green]OK - {AUTH_TT.name} cree[/green]")
    else:
        console.print(f"[yellow]Note - {AUTH_TT.name} absent[/yellow]")

    console.print("\n[bold cyan]Tu peux maintenant lancer simulation.py.[/bold cyan]")
    return 0


if __name__ == "__main__":
    sys.exit(main())