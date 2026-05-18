from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import datetime
import os

app = Flask(__name__)
app.secret_key = 'cs_perseverance_secret_key' # In production, use a secure random key
DATABASE = 'clinique.db'

# Mot de passe par défaut pour le médecin
MEDECIN_PASSWORD = "admin"

def init_db_if_not_exists():
    if not os.path.exists(DATABASE):
        print("Création automatique de la base de données...")
        import init_db
        init_db.init_db()

init_db_if_not_exists()

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/patient', methods=('GET', 'POST'))
def patient():
    if request.method == 'POST':
        nom = request.form['nom']
        prenom = request.form['prenom']
        age = request.form['age']
        residence = request.form['residence']
        date_rdv = request.form['date_rdv']

        if not nom or not prenom or not age or not residence:
            flash('Tous les champs sont obligatoires.', 'danger')
        else:
            conn = get_db_connection()
            # Enregistrer le patient
            cur = conn.cursor()
            cur.execute('INSERT INTO patients (nom, prenom, age, residence) VALUES (?, ?, ?, ?)',
                         (nom, prenom, age, residence))
            patient_id = cur.lastrowid
            
            # Enregistrer le rendez-vous (si une date est choisie)
            if date_rdv:
                 cur.execute('INSERT INTO rendez_vous (patient_id, date_heure) VALUES (?, ?)',
                             (patient_id, date_rdv))
            
            conn.commit()
            conn.close()
            flash('Inscription réussie ! Votre demande a été enregistrée.', 'success')
            return redirect(url_for('index'))

    return render_template('patient.html')

@app.route('/medecin/login', methods=('GET', 'POST'))
def medecin_login():
    if request.method == 'POST':
        password = request.form['password']
        if password == MEDECIN_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('medecin_dashboard'))
        else:
            flash('Mot de passe incorrect.', 'danger')
    
    return render_template('medecin_login.html')

@app.route('/medecin/logout')
def medecin_logout():
    session.pop('logged_in', None)
    return redirect(url_for('index'))

@app.route('/medecin/dashboard')
def medecin_dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('medecin_login'))
        
    conn = get_db_connection()
    
    # Récupérer les patients inscrits
    patients = conn.execute('SELECT * FROM patients ORDER BY id DESC').fetchall()
    
    # Récupérer le stock de médicaments
    medicaments = conn.execute('SELECT * FROM medicaments').fetchall()
    
    # Récupérer les rendez-vous du jour et du lendemain
    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days=1)
    
    rdv_aujourdhui = conn.execute("SELECT COUNT(*) as count FROM rendez_vous WHERE date(date_heure) = ?", (today,)).fetchone()['count']
    rdv_demain = conn.execute("SELECT COUNT(*) as count FROM rendez_vous WHERE date(date_heure) = ?", (tomorrow,)).fetchone()['count']
    
    # Récupérer la caisse
    caisse = conn.execute('SELECT solde_actuel FROM caisse WHERE id = 1').fetchone()
    solde = caisse['solde_actuel'] if caisse else 0.0
    
    # Récupérer les ordonnances
    ordonnances = conn.execute('''
        SELECT o.id, p.nom, p.prenom, o.date, o.total_prix 
        FROM ordonnances o 
        JOIN patients p ON o.patient_id = p.id 
        ORDER BY o.date DESC
    ''').fetchall()

    conn.close()
    return render_template('medecin_dashboard.html', 
                           patients=patients, 
                           medicaments=medicaments,
                           rdv_aujourdhui=rdv_aujourdhui,
                           rdv_demain=rdv_demain,
                           solde=solde,
                           ordonnances=ordonnances)

@app.route('/api/ordonnance', methods=['POST'])
def creer_ordonnance():
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Non autorisé'}), 401
        
    data = request.json
    patient_id = data.get('patient_id')
    medicaments_prescrits = data.get('medicaments') # Liste de dicts: {'id': 1, 'quantite': 2}
    
    if not patient_id or not medicaments_prescrits:
        return jsonify({'success': False, 'message': 'Données invalides'}), 400
        
    conn = get_db_connection()
    cur = conn.cursor()
    
    total_prix = 0.0
    try:
        # 1. Créer l'ordonnance
        cur.execute('INSERT INTO ordonnances (patient_id, total_prix) VALUES (?, ?)', (patient_id, 0))
        ordonnance_id = cur.lastrowid
        
        # 2. Ajouter les détails et mettre à jour le stock
        for med in medicaments_prescrits:
            med_id = med['id']
            qte = int(med['quantite'])
            
            # Récupérer le médicament pour le prix et le stock actuel
            medicament = cur.execute('SELECT * FROM medicaments WHERE id = ?', (med_id,)).fetchone()
            if not medicament:
                raise Exception(f"Médicament {med_id} introuvable.")
                
            if medicament['quantite_stock'] < qte:
                raise Exception(f"Stock insuffisant pour {medicament['nom']}.")
                
            sous_total = medicament['prix'] * qte
            total_prix += sous_total
            
            # Mettre à jour le stock
            cur.execute('UPDATE medicaments SET quantite_stock = quantite_stock - ? WHERE id = ?', (qte, med_id))
            
            # Ajouter au détail de l'ordonnance
            cur.execute('INSERT INTO ordonnance_details (ordonnance_id, medicament_id, quantite) VALUES (?, ?, ?)',
                        (ordonnance_id, med_id, qte))
                        
        # Mettre à jour le total de l'ordonnance
        cur.execute('UPDATE ordonnances SET total_prix = ? WHERE id = ?', (total_prix, ordonnance_id))
        
        # 3. Mettre à jour la caisse
        cur.execute('UPDATE caisse SET solde_actuel = solde_actuel + ? WHERE id = 1', (total_prix,))
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': str(e)}), 400
        
    conn.close()
    return jsonify({'success': True, 'message': 'Ordonnance enregistrée avec succès.'})

@app.route('/api/medicament', methods=['POST'])
def ajouter_medicament():
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Non autorisé'}), 401
        
    data = request.json
    nom = data.get('nom')
    quantite = data.get('quantite')
    prix = data.get('prix')
    
    if not nom or not quantite or not prix:
        return jsonify({'success': False, 'message': 'Données invalides'}), 400
        
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO medicaments (nom, quantite_stock, prix) VALUES (?, ?, ?)', (nom, int(quantite), float(prix)))
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'success': False, 'message': str(e)}), 400
        
    conn.close()
    return jsonify({'success': True, 'message': 'Médicament ajouté avec succès.'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
