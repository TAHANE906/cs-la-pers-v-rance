import sqlite3
import os

DATABASE = 'clinique.db'

def init_db():
    # Remove existing db if you want a fresh start, optional
    if os.path.exists(DATABASE):
        os.remove(DATABASE)
        
    connection = sqlite3.connect(DATABASE)
    
    with open('schema.sql') as f:
        connection.executescript(f.read())
        
    cur = connection.cursor()
    
    # Initialize the cash register (Caisse)
    cur.execute("INSERT INTO caisse (id, solde_actuel) VALUES (1, 0.0)")
    
    # 10 initial medicines
    medicaments_initiaux = [
        ("Paracétamol 500mg", 100, 500.0),
        ("Ibuprofène 400mg", 80, 800.0),
        ("Amoxicilline 1g", 50, 1500.0),
        ("Vitamine C", 120, 300.0),
        ("Sirop contre la toux", 40, 1200.0),
        ("Antipaludéen", 60, 2500.0),
        ("Diclofénac", 90, 600.0),
        ("Oméprazole", 70, 1000.0),
        ("Bétadine", 30, 800.0),
        ("Sérum physiologique", 150, 200.0)
    ]
    
    cur.executemany(
        "INSERT INTO medicaments (nom, quantite_stock, prix) VALUES (?, ?, ?)",
        medicaments_initiaux
    )
    
    connection.commit()
    connection.close()
    print("Base de données initialisée avec succès.")

if __name__ == '__main__':
    init_db()
