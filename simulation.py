"""
simulation.py — Menu principal du projet Jefe.
"""

import os
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel
from patchright.sync_api import sync_playwright

import site_taches

console = Console()

BANNIERE_JEFE = """
    ██╗███████╗███████╗███████╗
    ██║██╔════╝██╔════╝██╔════╝
    ██║█████╗  █████╗  █████╗  
██   ██║██╔══╝  ██╔══╝  ██╔══╝  
╚█████╔╝███████╗██║     ███████╗
 ╚════╝ ╚══════╝╚═╝     ╚══════╝
"""

def effacer_ecran():
    os.system('cls' if os.name == 'nt' else 'clear')

def afficher_menu_principal():
    effacer_ecran()
    console.print(f"[bold cyan]{BANNIERE_JEFE}[/bold cyan]", justify="center")
    console.print("[bold white]Automatisation PR.Social[/bold white]\n", justify="center")
    
    console.print("1. Lancer la session (Deja connecte)")
    console.print("2. Se connecter (Premiere fois / Session expiree)")
    console.print("3. Quitter")
    console.print("-" * 40)

def afficher_sous_menu(solde, nb_ig, nb_tt):
    effacer_ecran()
    
    console.print(Panel(
        f"[bold green]SOLDE PR.SOCIAL : ${solde}[/bold green]\n\n"
        f"Taches Instagram : [bold magenta]{nb_ig}[/bold magenta]\n"
        f"Taches TikTok    : [bold cyan]{nb_tt}[/bold cyan]",
        title="[bold]Tableau de bord[/bold]",
        border_style="cyan",
        expand=False
    ))
    
    console.print("\n1. Lancer les taches (Mode LENT)")
    console.print("2. Lancer les taches (Mode NORMAL)")
    console.print("3. Lancer les taches (Mode RAPIDE)")
    console.print("4. Retour au menu principal")
    console.print("-" * 40)

def gerer_sous_menu(page, context, solde, nb_ig, nb_tt):
    while True:
        afficher_sous_menu(solde, nb_ig, nb_tt)
        choix = Prompt.ask("Ton choix", choices=["1", "2", "3", "4"])
        
        delai_min, delai_max = 3, 5
        
        if choix == "1":
            delai_min, delai_max = 6, 9
            console.print(f"\n[bold yellow]Lancement en mode LENT. Le script tourne en H24. Appuie sur Ctrl+C pour arreter.[/bold yellow]")
        elif choix == "2":
            delai_min, delai_max = 3, 5
            console.print(f"\n[bold yellow]Lancement en mode NORMAL. Le script tourne en H24. Appuie sur Ctrl+C pour arreter.[/bold yellow]")
        elif choix == "3":
            delai_min, delai_max = 1.5, 2.5
            console.print(f"\n[bold yellow]Lancement en mode RAPIDE. Le script tourne en H24. Appuie sur Ctrl+C pour arreter.[/bold yellow]")
        elif choix == "4":
            break
            
        if choix in ["1", "2", "3"]:
            try:
                # La fonction tourne maintenant en boucle infinie jusqu'a Ctrl+C
                site_taches.executer_taches(page, context, delai_min, delai_max)
            except KeyboardInterrupt:
                console.print("\n\n[bold red]Arret manuel detecte (Ctrl+C).[/bold red]")
                break # On sort de la boucle pour revenir au menu

def main():
    with sync_playwright() as p:
        context = None
        page = None
        
        while True:
            afficher_menu_principal()
            try:
                choix = Prompt.ask("Que veux-tu faire ?", choices=["1", "2", "3"])
            except KeyboardInterrupt:
                console.print("\nA bientot !")
                break
            
            if choix == "1":
                context, page = site_taches.lancer_si_deja_connecte(p)
                if context:
                    solde, nb_ig, nb_tt = site_taches.recuperer_statistiques(page)
                    gerer_sous_menu(page, context, solde, nb_ig, nb_tt)
                    
            elif choix == "2":
                context, page = site_taches.se_connecter_manuellement(p)
                if context:
                    solde, nb_ig, nb_tt = site_taches.recuperer_statistiques(page)
                    gerer_sous_menu(page, context, solde, nb_ig, nb_tt)
                    
            elif choix == "3":
                effacer_ecran()
                console.print("A bientot !")
                break

if __name__ == "__main__":
    main()