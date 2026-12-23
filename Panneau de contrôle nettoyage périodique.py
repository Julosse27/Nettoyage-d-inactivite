r"""
Code de l'affichage pour le nettoyage périodique, créateur Julosse(https://github.com/Julosse27).
Si vous avez déconpilé ce code ou l'avez téléchargé depuis le repo github surtout ne l'executez pas en tant que programme python !!!
Cela aura comme effet de renomer l'exécutable python ou même encore pire. 
Et sur ce si votre but est de comprendre mon travail bon déchifrage 😝.
/!\ L'ia m'a aidé à écrire certains bout de code, j'esayerai de les désigner avec un commentaire et d'expliquer pourquoi ce choix /!\
"""

import tkinter as tk
from tkinter import ttk
from tkinter.filedialog import askdirectory
import os
from sqlite3 import connect, DatabaseError
from tkinter.messagebox import askokcancel, showinfo, showerror
from subprocess import run, Popen, DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP
from requests import get
import ctypes
import sys
from datetime import datetime
import json
from time import sleep


####################################################################
# Constantes                                                       #
####################################################################

VERSION = "V0.5"
CHEMIN_STOCKS = os.path.join(os.getenv("appdata"), "nettoyage périodique", "Stocks.sq3") # type: ignore

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "aout", "setptembre", "octobre", "novembre", "décembre"]

####################################################################
# Fonctions                                                        #
####################################################################

# Setup pour cette utilisation et les utilisations futures
def setup():
    chemin_data = os.path.join(os.getenv("appdata"), "nettoyage périodique") # pyright:ignore
    
    cree_taches_si_absentes() # Créé des tache automatique pour le bon fonctionnement de ce programme: 
                              # Elle exécute un .exe que j'ai aussi créé dont le code source peut être retrouvé ici: https://github.com/Julosse27/Nettoyage-d-inactivite/blob/main/Nettoyage.py

    with get("https://raw.github.com/Julosse27/Nettoyage-d-inactivite/main/Ressources/update.json") as response: # Récupère les infos de la dernière mise à jour en date
        infos_update = json.loads(response.content)

    if not os.path.exists(chemin_data): # Si l'utilisateur n'avait pas encore installé le logiciel
        # Mise en place de tout les fichier nécéssaires
        
        modifs = infos_update["files"]
        
        for name, link in modifs:
            chemin_fichier = os.path.join(chemin_data, name)
            with open(chemin_fichier, "wb") as file:
                with get(link) as response:
                    file.write(response.content)

        creation_base_donnees()
    else:
        if infos_update["version"] != VERSION:

            if askokcancel("Update", f"Une nouvelle version est disponible({infos_update["version"]}).\n\nVoulez-vous mettre à jour le logiciel ?", icon="question", default="ok"):
                nouveau_exe = os.path.join(os.path.dirname(sys.executable), f"Panneau de contrôle nettoyage périodique{infos_update["version"]}.exe")

                with open(nouveau_exe, "wb") as file:
                    with get(infos_update["new exe"]) as response:
                        file.write(response.content)

                modifs = infos_update["files"]

                for name, link in modifs:
                    chemin_fichier = os.path.join(chemin_data, name)
                    with open(chemin_fichier, "wb") as file:
                        with get(link) as response:
                            file.write(response.content)

                if infos_update["bd reset"] == True:
                    if os.path.exists(CHEMIN_STOCKS):
                        os.remove(CHEMIN_STOCKS)
                    creation_base_donnees()

                nom = sys.executable
                
                os.replace(nom, nom + ".old")
                os.rename(nouveau_exe, nom)

                Popen([nom],
                      env=update_env(),
                      creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                      close_fds=True)
                
                sys.exit(0)

    with open("test.txt", "at") as test:
        test.write(str(os.path.exists(sys.executable + ".old")))
    if os.path.exists(sys.executable + ".old"):
        sleep(5)
        os.remove(sys.executable + ".old")

def update_env():
    r"""
    Permet d'avoir un environnement nouveau pour éviter des erreurs lors de la mise à jour.

    /!\ L'ia m'a aidé à coder cette fonction /!\
    """
    env = os.environ.copy()
    for cle in list(env):
        if cle.startswith(("_MEI", "_PYI")) or cle in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE","TCL_LIBRARY", "TK_LIBRARY"):
            del env[cle]

    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"

    return env

def creation_base_donnees():
    """Création de la base de données de la version V1.0"""
    with connect(CHEMIN_STOCKS) as conn:
        cur = conn.cursor()
        cur.execute("create table parametres(chemin text primary key, jours_inactivite integer, actif boolean default true)")
        cur.execute("create table historique(nb_sup integer, date datetime default current_timestamp)")
        cur.close()

def cree_taches_si_absentes():
    """
    Créé les taches automatiques si elles n'exitent pas déjà. (Permetra d'éviter de demander les droits d'admin à chaque mise à jour)
    """
    chemin = os.path.join(os.getenv("appdata"), "nettoyage périodique") # pyright:ignore

    infos_tache = run(
        ["schtasks", "/query", "/tn", "nettoyage_planifie_ONLOGON", "/xml"],
        capture_output=True
    ) # Récupère les infos de la tache si elle existe

    if infos_tache.returncode != 0: # si la tache n'existe pas on la met en place
        # Demande les droits d'admin pour planifier une tache au démarage
        if not ctypes.windll.shell32.IsUserAnAdmin():
            ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, "", None, 1
            )

            sys.exit(0)

        # Créé une tache planifiee
        run([
            "schtasks", "/create",
            "/tn", "nettoyage_planifie_DAILY",
            "/tr", f'"{os.path.join(chemin, "Nettoyage.exe")}"',
            "/sc", "HOURLY",
            "/mo", "24",
            "/f"
        ])

        run([
            "schtasks", "/create",
            "/tn", "nettoyage_planifie_ONLOGON",
            "/tr", f'"{os.path.join(chemin, "Nettoyage.exe")}"',
            "/sc", "ONLOGON",
            "/f"
        ])

def demander_dossier():
    dossier = askdirectory()
    chemin_selectione.set(dossier if dossier != "" else "Aucun dossier de sélectioné pour l'instant")

def ajouter():
    dossier = chemin_selectione.get()
    nb_jours = nb_jours_inactivite.current() + 1

    if dossier == "Aucun dossier de sélectioné pour l'instant" or os.path.exists(dossier) == False: # Vérifier que le dossier est donné et si oui si il est valide
        showerror("Dossier non spécifié", "Vous devez donner un dossier valide pour que la supression automatique marche.")
        return
    elif nb_jours == 0:
        showerror("Nombre de jours invalide", "Vous devez donner un nombre de jours valide pour que la suppression automatique marche.")
        return
    
    if askokcancel("Avertissement", f"Est-ce que tu es sûr de vouloir suprimer tout les fichiers inutilisés depuis {nb_jours} jours dans le dossier {dossier} ?", icon="warning", default="cancel"):
        try:
            with connect(CHEMIN_STOCKS) as conn: # pyright:ignore
                cur = conn.cursor()
                cur.execute(f'insert into parametres(chemin, jours_inactivite) values("{dossier}", {nb_jours})')
                cur.close()
        except DatabaseError as e:
            if e.sqlite_errorname == "SQLITE_CONSTRAINT_PRIMARYKEY":
                showinfo("Dossier déjà monitoré", "Ce dossier est déjà enregistré dans la liste des dossiers à vérifier.\nSi vous voulez le modifier ou le suprimer veuillez vous référer à la partie gestion.")
            else:
                showerror("Error", f"Il y a eu une erreur.\nVoici le message d'erreur: {e}\n\nMerci de le communiquer au dévellopeur.")
        except Exception as e:
            showerror("Error", f"Il y a eu une erreur.\nVoici le message d'erreur: {e}\n\nMerci de le communiquer au dévellopeur.")
        refresh_actifs()
        nb_jours_inactivite.current(0)

def refresh_actifs():
    with connect(CHEMIN_STOCKS) as conn: 
        cur = conn.cursor()
        liste_actifs.set(list(map(lambda x: f"{"Activé" if x[2] else "Désactivé"} dans le dossier: " + x[0]+f" (après {str(x[1])} jours d'inactivité)",cur.execute("select * from parametres"))))
        cur.close()
        
def suppression():
    if listbox_gestion.curselection() == ():
        showinfo("Non sélectionné", "Sélectionnez le dossier que vous voulez suprimer avant d'appuyer sur ce bouton.")
        return
    chemin = "".join("".join(listbox_gestion.selection_get().split(" (")[:-1]).split(": ")[1:])
    print(chemin)
    with connect(CHEMIN_STOCKS) as conn: 
        cur = conn.cursor()
        cur.execute(f'delete from parametres where chemin = "{chemin}"')
        cur.close()
    refresh_actifs()

def modifier():
    if listbox_gestion.curselection() == ():
        showinfo("Non sélectionné", "Sélectionnez le dossier dont vous voulez modifier les paramètres avant d'appuyer sur ce bouton.")
        return
    
    chemin = ": ".join(" (".join(listbox_gestion.selection_get().split(" (")[:-1]).split(": ")[1:])

    win = tk.Toplevel(app, name="modif")
    win.geometry(f"420x90+{app.winfo_screenwidth() // 2 - 210}+{app.winfo_screenheight() // 2 - 145}")
    win.title("Modification d'un monitoring")
    tk.Label(win, text="A combien voulez vous mettre le nombre de jours d'inactivité (entre 1 et 180) ?").grid(row=0, column=0, columnspan=3)
    nb_jours = tk.Scale(win, orient="horizontal", showvalue=True, from_=1, to=180, length=250)
    actif = tk.BooleanVar()
    with connect(CHEMIN_STOCKS) as conn:
        cur = conn.cursor()
        resultat = cur.execute(f'select jours_inactivite, actif from parametres where chemin = "{chemin}"').fetchone()
        nb_jours.set(resultat[0])
        label_checkbox = "Désactiver ce monitoring" if resultat[1] else "Activer ce monitoring"
        cur.close()
    nb_jours.grid(row=1, column=0, columnspan=3)
    tk.Checkbutton(win, text=label_checkbox, variable=actif).grid(row=2, column=0)
    def callback():
        with connect(CHEMIN_STOCKS) as conn:
            cur = conn.cursor()
            cur.execute(f'update parametres set jours_inactivite = {int(nb_jours.get())}, actif = {actif.get() if label_checkbox == "Activer ce monitoring" else not actif.get()} where chemin = "{chemin}"')
            cur.close()
        refresh_actifs()
        win.destroy()
    tk.Button(win, text="Ok", command=callback).grid(row=2, column=1)

def historique_suivant():
    global indice_historique
    indice_historique += 1

    with connect(CHEMIN_STOCKS) as conn: 
        cur = conn.cursor()
        historique = cur.execute("select * from historique").fetchall()
        cur.close()

    if len(historique) != 0:
        if indice_historique >= len(historique):
            indice_historique = 0

        set_name_historique(historique)
    else:
        indice_historique = 0

def set_name_historique(historique):
    date = datetime.fromtimestamp(historique[indice_historique][1])

    taille_suprimee = historique[indice_historique][0]
    if taille_suprimee > 1024 ** 3:
        taille_suprimee = f"{taille_suprimee//1024**3}Go"
    elif taille_suprimee > 1024 ** 2:
        taille_suprimee = f"{taille_suprimee//1024**2}Mo"
    elif taille_suprimee > 1024:
        taille_suprimee = f"{taille_suprimee//1024}Ko"
    else:
        taille_suprimee = f"{taille_suprimee}o"
    
    affichage_historique.set(f"Le {date.day} {MOIS[date.month - 1]} {date.year} à {date.hour}:{date.minute:02d}.{date.second:02d}\nvous avez suprimé avec succés\n{taille_suprimee}\nde fichiers inutilisés.\n{indice_historique + 1}/{len(historique)}")

def historique_precedent():
    global indice_historique
    indice_historique -= 1

    with connect(CHEMIN_STOCKS) as conn: 
        cur = conn.cursor()
        historique = cur.execute("select * from historique").fetchall()
        cur.close()

    if len(historique) != 0:
        if indice_historique == -1:
            indice_historique = len(historique) - 1

        set_name_historique(historique)
    else:
        indice_historique = 0

def fin_historique():
    global indice_historique

    with connect(CHEMIN_STOCKS) as conn:
        cur = conn.cursor()
        historique = cur.execute("select * from historique").fetchall()
        cur.close()

    if len(historique) == 0:
        indice_historique = 0
        affichage_historique.set("\nAucun nettoyage n'a été fait pour l'instant\n\n")
    else:
        indice_historique = len(historique) - 1
        set_name_historique(historique)

def nettoyage_express():
    global flag_nettoyage_rapide
    if flag_nettoyage_rapide:
        return
    flag_nettoyage_rapide = True
    with connect(CHEMIN_STOCKS) as conn:
        cur = conn.cursor()
        taille_old_historique = len(cur.execute("select * from historique").fetchall())
        cur.close()
    run([os.path.join(os.getenv("appdata"), "nettoyage périodique", "Nettoyage.exe")]) # type: ignore
    with connect(CHEMIN_STOCKS) as conn:
        cur = conn.cursor()
        historique = cur.execute("select * from historique").fetchall()
        if len(historique) != taille_old_historique:
            taille_suprimee = historique[-1][0]
        else:
            taille_suprimee = 0
        cur.close()
    if taille_suprimee > 1024 ** 3:
        taille_suprimee = f"{taille_suprimee//1024**3}Go"
    elif taille_suprimee > 1024 ** 2:
        taille_suprimee = f"{taille_suprimee//1024**2}Mo"
    elif taille_suprimee > 1024:
        taille_suprimee = f"{taille_suprimee//1024}Ko"
    else:
        taille_suprimee = f"{taille_suprimee}o"
    
    showinfo("Nettoyage terminé", f"Vous avez nettoyé avec sucés {taille_suprimee} de fichier inutilisés.")
    flag_nettoyage_rapide = False

    fin_historique()

setup()

####################################################################
# Programme principal                                              #
####################################################################

# Création de la fenêtre
app = tk.Tk()
app.geometry(f"700x360+{app.winfo_screenwidth() // 2 - 350}+{app.winfo_screenheight() // 2 - 320}")
app.title("Panneau de contrôle nettoyage périodique")
app.iconbitmap(os.path.join(os.getenv("appdata"), "nettoyage périodique", "logo.ico")) # type: ignore

# Frames principales
frame_principale = tk.Frame(app)
frame_creation = tk.LabelFrame(frame_principale, text="Mise en place")
frame_historique = tk.LabelFrame(frame_principale, text="Historique des supressions")
frame_gestion = tk.LabelFrame(app, text="Gestions des dossiers")

# Variables
flag_nettoyage_rapide = False
nb_jours_inactivite = ttk.Combobox(frame_creation, values=[str(i) for i in range(1, 180)], width= 3)
nb_jours_inactivite.current(0)
chemin_selectione = tk.StringVar(value="Aucun dossier de sélectioné pour l'instant")
affichage_historique = tk.StringVar(value="\nAucun nettoyage n'a été fait pour l'instant\n\n")
indice_historique = -1
liste_actifs = tk.Variable()

# Elément pour les création
nb_jours_inactivite.grid(column=1, row=1)
tk.Button(frame_creation, text="Sélectioner un dossier", command=demander_dossier).grid(column=2, row=1)
tk.Label(frame_creation, textvariable=chemin_selectione).grid(column=1, columnspan=2, row=2, pady=10)
tk.Button(frame_creation, text="Ajouter ce dossier aux dossier monitorés.", command=ajouter).grid(column=1,columnspan=2, row=5, pady=(0, 10), padx=10)

# Eléments pour la gestion
listbox_gestion = tk.Listbox(frame_gestion, listvariable=liste_actifs, width=100, justify="center", height=5)
listbox_gestion.grid(column=0, row=0, columnspan=2)
refresh_actifs()
tk.Button(frame_gestion, text="Suprimer ce monitoring", command=suppression).grid(column=0, row=1)
tk.Button(frame_gestion, text="Modifier ce monitoring", command=modifier).grid(column=1, row=1)

# Eléments pour l'historique
tk.Label(frame_historique, text="Voici l'historique de tout les netoyages\nque ce logiciel à effectué.").grid(row=1, column=1, columnspan=3)
tk.Label(frame_historique, textvariable=affichage_historique).grid(row=2, column=2)
fin_historique()
tk.Button(frame_historique, text="←", command=historique_suivant).grid(row=2, column=1, sticky="ws")
tk.Button(frame_historique, text="→", command=historique_precedent).grid(row=2, column=3, sticky="es")

# Eléments généraux
tk.Label(app, text="Cette application est encore en développement et ne présente aucune mesure de sécurité sur les supressions\nne l'utiliser que sur des dossiers que vous voulez gérer !\nVous êtes garant des dossiers que vous mettez !", fg="red").pack(side='top')
frame_principale.pack()
frame_creation.grid(row=1, column=1, columnspan=1, padx= 40, sticky="ns")
frame_historique.grid(row=1, column=2, columnspan=1, padx= 40)
frame_gestion.pack()
tk.Button(app, text='Nettoyage rapide', command=nettoyage_express).pack(side='bottom')

app.mainloop()