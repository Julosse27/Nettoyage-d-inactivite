import os
from time import time
from sqlite3 import connect
from pathlib import Path

CHEMIN_STOCKS = os.path.join(os.getenv("appdata"), "nettoyage périodique", "Stocks.sq3") # pyright:ignore

def menage(dossier, jours_inactifs):
    seuil_secondes = jours_inactifs * 86400
    maintenant = time()
    taille_fichiers_supp = 0

    for racine, _, fichiers in os.walk(dossier):
        for nom_fichier in fichiers:
            chemin = os.path.join(racine, nom_fichier)
            dernier_modif = os.path.getmtime(chemin)
            inactivite = maintenant - dernier_modif

            if inactivite > seuil_secondes:
                taille_fichiers_supp += Path(chemin).stat().st_size
                os.remove(chemin)

    return taille_fichiers_supp

with connect(CHEMIN_STOCKS) as conn:
    cur = conn.cursor()

    liste_a_supp = cur.execute("select * from parametres").fetchall()
    taille_fichiers_supp = 0
    for dossier, jours_inactivite, actif in liste_a_supp:
        if actif:
            taille_fichiers_supp += menage(dossier, jours_inactivite)

    if taille_fichiers_supp != 0:
        cur.execute(f"insert into historique(nb_sup, date) values({taille_fichiers_supp}, {time()})")

    cur.close()