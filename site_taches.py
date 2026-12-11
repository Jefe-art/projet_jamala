"""
site_taches.py — Module de gestion du site PR.Social (Instagram + TikTok).
"""

import os
import subprocess
import time
import socket
import random
import re
from pathlib import Path
from patchright.sync_api import sync_playwright, TimeoutError as PWTimeoutError, Error as PWError
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

console = Console()

DOSSIER = Path(__file__).parent
PROFIL_DIR = DOSSIER / "profil_chrome_persistant"
URL_LOGIN = "https://pr.social/login"
URL_DASHBOARD = "https://pr.social/dashboard"
URL_TASKS = "https://pr.social/tasks"
PORT_CDP = "9222"

def effacer_ecran():
    os.system('cls' if os.name == 'nt' else 'clear')

def est_port_ouvert(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex(('127.0.0.1', int(port))) == 0

def obtenir_onglet_pr_social(context, url_depart):
    for page in context.pages:
        if "pr.social" in page.url:
            page.bring_to_front()
            if url_depart not in page.url:
                page.goto(url_depart, wait_until="domcontentloaded", timeout=30000)
            return page
    page = context.new_page()
    page.goto(url_depart, wait_until="domcontentloaded", timeout=30000)
    return page

def lancer_navigateur_brut(playwright, url_depart=None):
    PROFIL_DIR.mkdir(parents=True, exist_ok=True)
    
    if est_port_ouvert(PORT_CDP):
        try:
            browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT_CDP}")
            context = browser.contexts[0]
            if url_depart:
                page = obtenir_onglet_pr_social(context, url_depart)
            else:
                page = context.pages[0] if context.pages else context.new_page()
            page.set_default_timeout(30000)
            return context, page
        except Exception:
            pass

    console.print("[yellow]Lancement du navigateur...[/yellow]")
    
    for nom in ["SingletonLock", "SingletonCookie", "SingletonSocket", "DevToolsActivePort"]:
        chemin = PROFIL_DIR / nom
        if chemin.exists():
            try: chemin.unlink()
            except: pass

    chemin_chromium = playwright.chromium.executable_path
    commande = [
        chemin_chromium,
        f"--remote-debugging-port={PORT_CDP}",
        f"--user-data-dir={PROFIL_DIR}",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    if url_depart:
        commande.append(url_depart)
        
    subprocess.Popen(commande, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    time.sleep(3)
    
    browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT_CDP}")
    context = browser.contexts[0]
    
    for url in ["https://www.instagram.com", "https://www.tiktok.com"]:
        if not any(url.split('//')[1] in p.url for p in context.pages):
            p_extra = context.new_page()
            p_extra.goto(url, wait_until="domcontentloaded", timeout=30000)
            
    page = obtenir_onglet_pr_social(context, url_depart) if url_depart else context.pages[0]
    if url_depart and url_depart not in page.url:
        page.goto(url_depart, wait_until="domcontentloaded", timeout=30000)
    page.set_default_timeout(30000)
    page.bring_to_front()
    return context, page

def lancer_si_deja_connecte(playwright):
    effacer_ecran()
    console.rule("[bold cyan]Lancement de la session[/bold cyan]")
    context, page = lancer_navigateur_brut(playwright, URL_DASHBOARD)
    try:
        if "pr.social" not in page.url or "login" in page.url:
            page.goto(URL_DASHBOARD, timeout=30000, wait_until="domcontentloaded")
        if "pr.social" not in page.url or "login" in page.url:
            console.print("[bold red]Tu n'es pas connecte ! Utilise l'option 2.[/bold red]")
            return None, None
        console.print("[bold green]Session active chargee ![/bold green]")
        return context, page
    except Exception as e:
        console.print(f"[bold red]Erreur : {e}[/bold red]")
        return None, None

def se_connecter_manuellement(playwright):
    effacer_ecran()
    console.rule("[bold cyan]Connexion manuelle[/bold cyan]")
    context, page = lancer_navigateur_brut(playwright, URL_LOGIN)

    console.print(Panel(
        "[bold yellow]CONNEXION MANUELLE REQUISE[/bold yellow]\n\n"
        "Connecte-toi a PR.Social dans la fenetre Chromium.\n"
        "Appuie sur ENTRÉE une fois sur le tableau de bord.",
        border_style="yellow"
    ))
    input("\nAppuie sur ENTRÉE...")

    try:
        page = obtenir_onglet_pr_social(context, URL_DASHBOARD)
        if "login" in page.url:
            console.print("[bold red]Erreur : Tu n'es pas connecte.[/bold red]")
            return None, None
        console.print("[bold green]Connexion reussie ![/bold green]")
        return context, page
    except Exception as e:
        console.print(f"[bold red]Erreur : {e}[/bold red]")
        return None, None

def recuperer_statistiques(page):
    solde = "0.00"
    nb_ig = "0"
    nb_tt = "0"
    
    try:
        page.goto(URL_DASHBOARD, wait_until="domcontentloaded", timeout=30000)
        time.sleep(2)
        try:
            solde_element = page.locator("span.c").first
            if solde_element.count() > 0:
                solde = solde_element.inner_text()
        except: pass
            
        page.goto(URL_TASKS, wait_until="domcontentloaded", timeout=30000)
        time.sleep(2)
        
        try:
            ig_element = page.locator('button[data-net="instagram"] small')
            if ig_element.count() > 0:
                nb_ig = ig_element.first.inner_text()
        except: pass
            
        try:
            tt_element = page.locator('button[data-net="tiktok"] small')
            if tt_element.count() > 0:
                nb_tt = tt_element.first.inner_text()
        except: pass
            
    except Exception as e:
        pass
        
    return solde, nb_ig, nb_tt

def gerer_action_reseau(onglet_reseau, nom_reseau, type_action):
    if not onglet_reseau:
        return
    
    onglet_reseau.bring_to_front()
    
    console.print(f"[yellow]Chargement de {nom_reseau}... (patientez)[/yellow]")
    
    try:
        # --- ATTENTE INTELLIGENTE DU CHARGEMENT DE LA PAGE ---
        onglet_reseau.wait_for_load_state("domcontentloaded", timeout=15000)
        
        if nom_reseau == "Instagram":
            try:
                # On attend qu'un conteneur principal apparaisse
                onglet_reseau.wait_for_selector("section, article", timeout=10000)
            except: pass

            if type_action == "like":
                # CORRECTION DU SELECTEUR POUR EVITER L'ERREUR CSS
                deja_like = onglet_reseau.locator('section svg[aria-label*="n\'aime"]').count() > 0
                
                if deja_like:
                    console.print("[yellow]Deja aime (already_liked).[/yellow]")
                else:
                    heart = onglet_reseau.locator('section svg[aria-label*="aime"]').first
                    if heart.count() > 0:
                        console.print("[green]Bouton J'aime principal trouve ! Clic en cours...[/green]")
                        try:
                            heart.locator("xpath=ancestor::*[@role='button'][1]").click(timeout=3000)
                        except:
                            heart.click(force=True)
                    else:
                        console.print("[yellow]Coeur introuvable via selecteur. Recherche du plus grand nombre...[/yellow]")
                        boutons_actions = onglet_reseau.locator("section div[role='button']")
                        max_val = -1
                        index_max = -1
                        
                        for i in range(boutons_actions.count()):
                            try:
                                texte = boutons_actions.nth(i).inner_text().replace(" ", "").replace("\n", "")
                                if texte.isdigit():
                                    val = int(texte)
                                    if val > max_val:
                                        max_val = val
                                        index_max = i
                            except: pass
                                
                        if index_max != -1:
                            console.print(f"[green]Plus grand nombre trouve : {max_val}. Clic...[/green]")
                            boutons_actions.nth(index_max).click(force=True)
                        else:
                            console.print("[red]Bouton J'aime et chiffres introuvables.[/red]")
            else:
                # --- FOLLOW INSTAGRAM (Attente intelligente au lieu de sleep) ---
                try:
                    bouton_suivre = onglet_reseau.locator("button:has-text('Suivre'), div[role='button']:has-text('Suivre')").first
                    bouton_suivre.wait_for(state="visible", timeout=8000) # Attend jusqu'a 8 secondes
                    console.print("[green]Clic sur 'Suivre' (Instagram) ![/green]")
                    bouton_suivre.click()
                except Exception:
                    console.print("[yellow]Bouton Suivre introuvable. Verification si c'est un Like...[/yellow]")
                    deja_like = onglet_reseau.locator('section svg[aria-label*="n\'aime"]').count() > 0
                    if deja_like:
                        console.print("[yellow]Deja aime (already_liked).[/yellow]")
                    else:
                        heart = onglet_reseau.locator('section svg[aria-label*="aime"]').first
                        if heart.count() > 0:
                            try:
                                heart.locator("xpath=ancestor::*[@role='button'][1]").click(timeout=3000)
                            except:
                                heart.click(force=True)
                            console.print("[green]Like effectue via fallback (Instagram) ![/green]")
                        else:
                            console.print("[red]Ni Suivre ni J'aime trouve.[/red]")
                    
        elif nom_reseau == "TikTok":
            try:
                # On attend qu'une video ou un conteneur apparaisse
                onglet_reseau.wait_for_selector("video, [data-e2e='recommend-list-item-container']", timeout=10000)
            except: pass

            if type_action == "like":
                video_tiktok = onglet_reseau.locator("video").first
                if video_tiktok.count() > 0 and video_tiktok.is_visible():
                    console.print("[green]Double clic sur la video pour 'J'aime' (TikTok) ![/green]")
                    video_tiktok.dblclick()
                else:
                    console.print("[green]Double clic generique (TikTok) ![/green]")
                    onglet_reseau.mouse.dblclick(400, 400)
            else:
                # --- FOLLOW TIKTOK (Attente intelligente) ---
                try:
                    bouton_suivre = onglet_reseau.locator("button:has-text('Suivre')").first
                    bouton_suivre.wait_for(state="visible", timeout=8000)
                    console.print("[green]Clic sur 'Suivre' (TikTok) ![/green]")
                    bouton_suivre.click()
                except:
                    console.print("[yellow]Bouton Suivre introuvable (TikTok).[/yellow]")
                    
    except Exception as e:
        console.print(f"[red]Erreur lors de l'action {nom_reseau} : {e}[/red]")
        
    onglet_reseau.close()

def attendre_pause(page, nom_reseau="Tous"):
    try:
        bandeau = page.locator("text=Une pause pour protéger vos comptes").first
        if bandeau.is_visible():
            texte = page.locator("text=Une pause pour protéger vos comptes").locator("..").inner_text()
            match = re.search(r'(\d+)\s*min', texte)
            if match:
                minutes = int(match.group(1))
                console.print(f"\n[bold red]PAUSE DETECTEE : {minutes} minutes.[/bold red]")
                console.print(f"[bold yellow]Le script va attendre {minutes} minutes avant de reprendre...[/bold yellow]")
                
                for i in range(minutes, 0, -1):
                    console.print(f"[dim]Reprise dans {i} minutes... (Ctrl+C pour arreter)[/dim]")
                    time.sleep(60)
                
                console.print(f"[bold green]Fin de la pause. Reprise du travail ![/bold green]")
                return True
    except:
        pass
    return False

def executer_taches(page, context, delai_min, delai_max):
    compteur = 0
    
    # --- INITIALISATION ---
    try:
        page.goto(URL_TASKS, wait_until="domcontentloaded", timeout=30000)
        time.sleep(2)
        
        console.print("[yellow]Selection du filtre 'Tous'...[/yellow]")
        page.locator('button[data-net=""]').first.click()
        time.sleep(1.5)
        
        taches = page.locator('button.trow')
        if taches.count() == 0:
            if attendre_pause(page):
                page.goto(URL_TASKS, wait_until="domcontentloaded")
                time.sleep(2)
                page.locator('button[data-net=""]').first.click()
                time.sleep(1.5)
                taches = page.locator('button.trow')
            
        if taches.count() > 0:
            taches.first.click()
            time.sleep(1.5)
        
    except Exception as e:
        console.print(f"[bold red]Erreur d'initialisation : {e}[/bold red]")
        return False
    
    # --- BOUCLE INFINIE (H24/7) ---
    while True:
        compteur += 1
        console.print(f"\n[bold cyan]--- TACHE {compteur} ---[/bold cyan]")
        
        onglet_reseau = None
        action_effectuee = False
        
        type_action = "follow" 
        reseau_courant = "instagram"
        nom_reseau_affiche = "Instagram"
        
        try:
            # 1. GESTION DU BOUTON CONTINUER
            try:
                bouton_continuer = page.locator("button:has-text('Continuer')").first
                if bouton_continuer.is_visible(timeout=1000):
                    console.print("[bold yellow]Detection de 'Continuer'. Tentative de clic...[/bold yellow]")
                    bouton_continuer.click(timeout=2000)
                    time.sleep(2)
            except:
                pass

            # 2. GESTION DU BOUTON COMMENCER & DETECTION
            try:
                bouton_commencer = page.locator("button:has-text('Commencer')").first
                if bouton_commencer.is_visible(timeout=1000):
                    try:
                        titre_tache = page.locator("div[role='dialog'] h2, .modal-content h2, h2").first.inner_text()
                        console.print(f"[dim]Titre lu : {titre_tache}[/dim]")
                        
                        if "TikTok" in titre_tache:
                            reseau_courant = "tiktok"
                            nom_reseau_affiche = "TikTok"
                        else:
                            reseau_courant = "instagram"
                            nom_reseau_affiche = "Instagram"

                        if "J'aime" in titre_tache or "aime" in titre_tache.lower():
                            type_action = "like"
                            console.print(f"[cyan]Detecte : {nom_reseau_affiche} - J'AIME (Like)[/cyan]")
                        else:
                            type_action = "follow"
                            console.print(f"[cyan]Detecte : {nom_reseau_affiche} - ABONNEMENT (Follow)[/cyan]")
                            
                    except Exception as e:
                        console.print(f"[red]Erreur lecture titre : {e}[/red]")

                    console.print("[yellow]Clic sur 'Commencer'...[/yellow]")
                    bouton_commencer.click(timeout=3000)
                    time.sleep(2) 
            except:
                pass

            # 3. GESTION DES POPUPS APRES COMMENCER
            try:
                bouton_autre_tache = page.locator("button:has-text(\"Ouvrir l'autre\")").first
                bouton_autre_tache.wait_for(state="visible", timeout=5000)
                console.print("[bold yellow]Popup 'Autre tache en cours' detectee. Clic...[/bold yellow]")
                bouton_autre_tache.click(timeout=3000)
                time.sleep(2.5)
                continue
            except: pass

            try:
                bouton_suivante_modal = page.locator("button:has-text('che suivante')").first
                bouton_suivante_modal.wait_for(state="visible", timeout=2000)
                console.print("[bold yellow]Tache indisponible. Clic sur 'Tache suivante'...[/bold yellow]")
                bouton_suivante_modal.click(timeout=3000)
                time.sleep(2)
                continue
            except: pass

            try:
                bouton_autres = page.locator("button:has-text(\"Afficher d'autres\")").first
                bouton_autres.wait_for(state="visible", timeout=2000)
                console.print("[bold yellow]Popup 'Verification'. Clic sur 'Afficher d'autres taches'...[/bold yellow]")
                bouton_autres.click(timeout=3000)
                time.sleep(2)
                continue
            except: pass

            # 4. RECHERCHE DU LIEN
            try:
                lien_reseau = page.locator(f"a[href*='{reseau_courant}.com']").first
                if lien_reseau.is_visible(timeout=3000):
                    console.print(f"[green]Lien {nom_reseau_affiche} trouve ![/green]")
                    with context.expect_page() as new_page_info:
                        lien_reseau.click(timeout=3000)
                    onglet_reseau = new_page_info.value
                    action_effectuee = True
            except: pass

            # 5. ACTION SUR LE RESEAU
            if onglet_reseau:
                gerer_action_reseau(onglet_reseau, nom_reseau_affiche, type_action)
                page.bring_to_front()
                time.sleep(1)

                try:
                    bouton_verifier = page.locator("button:has-text('rifier mon')").first
                    if bouton_verifier.is_visible(timeout=3000):
                        console.print("[yellow]Clic sur le bouton de verification...[/yellow]")
                        bouton_verifier.click(timeout=3000)
                        time.sleep(1.5)
                except: pass

                try:
                    bouton_suivante = page.locator("button:has-text('che suivante')").first
                    if bouton_suivante.is_visible(timeout=3000):
                        console.print("[yellow]Clic sur 'Tache suivante'...[/yellow]")
                        bouton_suivante.click(timeout=3000)
                        time.sleep(1.5)
                except: pass

            # 6. GESTION DE L'ECHEC
            if not action_effectuee:
                console.print(f"[red]Echec ou plus de taches. Verification...[/red]")
                try:
                    page.goto(URL_TASKS, wait_until="domcontentloaded", timeout=30000)
                    time.sleep(2)
                except Exception as e:
                    console.print(f"[bold red]Erreur reseau. Attente de 1 minute...[/bold red]")
                    time.sleep(60)
                    continue
                    
                page.locator('button[data-net=""]').first.click()
                time.sleep(1.5)
                
                taches_restantes = page.locator('button.trow').count()
                if taches_restantes == 0:
                    console.print(f"[bold yellow]Plus de taches disponibles sur 'Tous'.[/bold yellow]")
                    if attendre_pause(page):
                        continue
                    else:
                        console.print("[bold yellow]Attente de 5 minutes avant de re-verifier...[/bold yellow]")
                        time.sleep(300)
                        page.goto(URL_TASKS, wait_until="domcontentloaded")
                        time.sleep(2)
                        page.locator('button[data-net=""]').first.click()
                        time.sleep(1.5)
                        if page.locator('button.trow').count() > 0:
                             page.locator('button.trow').first.click()
                             time.sleep(1.5)
                        continue
                else:
                    console.print(f"[yellow]Il reste {taches_restantes} taches. On continue...[/yellow]")
                    page.locator('button.trow').first.click()
                    time.sleep(1.5)

            # Pause de sécurité entre les tâches
            delai = random.uniform(delai_min, delai_max)
            time.sleep(delai)
            
        except KeyboardInterrupt:
            console.print("\n[bold red]Arret manuel detecte (Ctrl+C).[/bold red]")
            raise
        except Exception as e:
            console.print(f"[bold red]Erreur inattendue dans la boucle : {e}[/bold red]")
            console.print("[yellow]Attente de 10 secondes avant de reprendre...[/yellow]")
            time.sleep(10)