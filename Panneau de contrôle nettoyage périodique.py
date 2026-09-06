import tkinter as tk
from tkinter.filedialog import askdirectory
import os
from sqlite3 import connect, DatabaseError
from tkinter.messagebox import askokcancel, showinfo, showerror
from subprocess import run
from requests import get
import ctypes
import sys
from datetime import datetime

####################################################################
# Fonctions                                                        #
####################################################################

# Setup pour cette utilisation et les utilisations futures
def setup():
    chemin = os.path.join(os.getenv("appdata"), "nettoyage périodique") # pyright:ignore

    # Vérification si l'utilisateur à déjà fait l'installation
    if os.path.exists(chemin) and os.path.exists(os.path.join(chemin, "Stocks.sq3")) and os.path.exists(os.path.join(chemin, "Nettoyage.exe")) and os.path.exists(os.path.join(chemin, "logo.ico")): 
        return
    
    # Demande les droits d'admin pour planifier une tache au démarage
    if not ctypes.windll.shell32.IsUserAnAdmin():
        ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, "", None, 1
        )
        sys.exit(0)

    # Créé le dossier si il n'existe pas (en cas d'erreur dans le premier setup)
    if not os.path.exists(chemin):
        os.mkdir(chemin)
    
    # Créé la base de données si elle n'existe pas (en cas d'erreur dans le premier setup)
    if not os.path.exists(os.path.join(chemin, "Stocks.sq3")):
        with connect(os.path.join(chemin, "Stocks.sq3")) as conn:
            cur = conn.cursor()
            cur.execute("create table parametres(chemin text primary key, jours_inactivite integer, actif boolean default true)")
            cur.execute("create table historique(nb_sup integer, date datetime default current_timestamp)")
            cur.close()
            
    # Télécharge le nettoyeur si il n'existe pas déjà (en cas d'erreur dans le premier setup)
    if not os.path.exists(os.path.join(chemin, "Nettoyage.exe")):
        with get("https://bot-discord-13wx.onrender.com/download/Nettoyage.exe") as response:
            with open(os.path.join(chemin, "Nettoyage.exe"), "xb") as file:
                file.write(response.content)

    # Télécharge le logo s'il n'est pas déjà en place
    if not os.path.exists(os.path.join(chemin, "logo.ico")):
        with get("https://bot-discord-13wx.onrender.com/download/logo_netoyage.ico") as response:
            with open(os.path.join(chemin, "logo.ico"), "xb") as file:
                file.write(response.content)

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
    nb_jours = nb_jours_inactivite.get()

    if dossier == "Aucun dossier de sélectioné pour l'instant" or os.path.exists(dossier) == False: # Vérifier que le dossier est donné et si oui si il est valide
        showerror("Dossier non spécifié", "Vous devez donner un dossier valide pour que la supression automatique marche.")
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
    
    affichage_historique.set(f"Le {date.day} {MOIS[date.month - 1]} {date.year} à {date.hour}:{date.minute:02d}.{date.second:02d}\nvous avez suprimé avec succés\n{taille_suprimee}\nde fichiers inutilisés.")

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
frame_creation = tk.LabelFrame(frame_principale, text="Mise en place de la supression automatique")
frame_gestion = tk.LabelFrame(app, text="Gestion des monitoring précédents")
frame_historique = tk.LabelFrame(frame_principale, text="Historique des supressions")

# Variables
flag_nettoyage_rapide = False
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "aout", "setptembre", "octobre", "novembre", "décembre"]
CHEMIN_STOCKS = os.path.join(os.getenv("appdata"), "nettoyage périodique", "Stocks.sq3") # type: ignore
chemin_selectione = tk.StringVar(value="Aucun dossier de sélectioné pour l'instant")
nb_jours_inactivite = tk.IntVar(value=1)
affichage_historique = tk.StringVar(value="\nAucun nettoyage n'a été fait pour l'instant\n\n")
indice_historique = -1
liste_actifs = tk.Variable()

# Elément pour les création
tk.Scale(frame_creation, orient="horizontal", variable=nb_jours_inactivite, label="Nombre de jours d'inactivité", showvalue=True, from_=1, to=180, length=250).pack()
tk.Button(frame_creation, text="Sélectioner un dossier", command=demander_dossier).pack()
tk.Label(frame_creation, textvariable=chemin_selectione).pack()
tk.Button(frame_creation, text="Ajouter ce dossier aux dossier monitorés.", command=ajouter).pack()

# Eléments pour la gestion
listbox_gestion = tk.Listbox(frame_gestion, listvariable=liste_actifs, width=100, justify="center", height=5)
listbox_gestion.grid(column=0, row=0, columnspan=2)
refresh_actifs()
tk.Button(frame_gestion, text="Suprimer ce monitoring", command=suppression).grid(column=0, row=1)
tk.Button(frame_gestion, text="Modifier ce mobitoring", command=modifier).grid(column=1, row=1)

# Eléments pour l'historique
tk.Label(frame_historique, text="Voici l'historique de tout les netoyages\nque ce logiciel à effectué.\n").pack()
tk.Label(frame_historique, textvariable=affichage_historique).pack()
fin_historique()
tk.Button(frame_historique, text="←", command=historique_suivant).pack(side='left')
tk.Button(frame_historique, text="→", command=historique_precedent).pack(side="right")

# Eléments généraux
tk.Label(app, text="Cette application est encore en développement et ne présente aucune mesure de sécurité sur les supressions\nne l'utiliser que sur des dossiers qui sont sûrs !", fg="red").pack(side='top')
frame_principale.pack()
frame_creation.pack(side='left')
frame_historique.pack(side='right')
frame_gestion.pack()
tk.Button(app, text='Nettoyage rapide', command=nettoyage_express).pack(side='bottom')

app.mainloop()