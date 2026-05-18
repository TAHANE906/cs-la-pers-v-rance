DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS medicaments;
DROP TABLE IF EXISTS rendez_vous;
DROP TABLE IF EXISTS ordonnances;
DROP TABLE IF EXISTS ordonnance_details;
DROP TABLE IF EXISTS caisse;

CREATE TABLE patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    prenom TEXT NOT NULL,
    age INTEGER NOT NULL,
    residence TEXT NOT NULL
);

CREATE TABLE medicaments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    quantite_stock INTEGER NOT NULL,
    prix REAL NOT NULL
);

CREATE TABLE rendez_vous (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    date_heure DATETIME NOT NULL,
    statut TEXT DEFAULT 'Prévu',
    FOREIGN KEY (patient_id) REFERENCES patients (id)
);

CREATE TABLE ordonnances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    date DATETIME DEFAULT CURRENT_TIMESTAMP,
    total_prix REAL NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients (id)
);

CREATE TABLE ordonnance_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordonnance_id INTEGER NOT NULL,
    medicament_id INTEGER NOT NULL,
    quantite INTEGER NOT NULL,
    FOREIGN KEY (ordonnance_id) REFERENCES ordonnances (id),
    FOREIGN KEY (medicament_id) REFERENCES medicaments (id)
);

CREATE TABLE caisse (
    id INTEGER PRIMARY KEY CHECK (id = 1), -- Ensure only one row
    solde_actuel REAL NOT NULL DEFAULT 0.0
);
