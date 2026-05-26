import sqlite3
import customtkinter as ctk
from tkinter import messagebox
import os
from datetime import datetime
import hashlib
import threading
import sys
import io
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE_DIR, "programmi_idee.db")
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()
def db_start():
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.execute("CREATE TABLE IF NOT EXISTS utenti (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, password TEXT NOT NULL)")
    cursor.execute("CREATE TABLE IF NOT EXISTS temi (id INTEGER PRIMARY KEY AUTOINCREMENT, utente_id INTEGER, nome TEXT NOT NULL, FOREIGN KEY (utente_id) REFERENCES utenti(id) ON DELETE CASCADE, UNIQUE(utente_id, nome))")
    cursor.execute("CREATE TABLE IF NOT EXISTS idee (id INTEGER PRIMARY KEY AUTOINCREMENT, utente_id INTEGER, tema_id INTEGER, titolo TEXT NOT NULL, descrizione TEXT, codice TEXT, data_creazione TEXT, data_modifica TEXT, FOREIGN KEY (utente_id) REFERENCES utenti(id) ON DELETE CASCADE, FOREIGN KEY (tema_id) REFERENCES temi(id) ON DELETE CASCADE)")
    cursor.execute("PRAGMA table_info(idee);")
    colonne = [col[1] for col in cursor.fetchall()]
    if "utente_id" not in colonne:
        cursor.execute("ALTER TABLE idee ADD COLUMN utente_id INTEGER REFERENCES utenti(id) ON DELETE CASCADE;")
    cursor.execute("PRAGMA table_info(temi);")
    colonne_temi = [col[1] for col in cursor.fetchall()]
    if "utente_id" not in colonne_temi:
        cursor.execute("ALTER TABLE temi ADD COLUMN utente_id INTEGER REFERENCES utenti(id) ON DELETE CASCADE;")
    connection.commit()
    connection.close()
def pacifica_vecchi_dati(user_id):
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("UPDATE temi SET utente_id = ? WHERE utente_id IS NULL", (user_id,))
    cursor.execute("UPDATE idee SET utente_id = ? WHERE utente_id IS NULL", (user_id,))
    connection.commit()
    connection.close()
def register_user(username, password):
    try:
        connection = sqlite3.connect(DB)
        cursor = connection.cursor()
        cursor.execute("INSERT INTO utenti (username, password) VALUES (?, ?)", (username, hash_password(password)))
        connection.commit()
        connection.close()
        return True
    except sqlite3.IntegrityError:
        return False
def login_user(username, password):
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("SELECT id FROM utenti WHERE username = ? AND password = ?", (username, hash_password(password)))
    user = cursor.fetchone()
    connection.close()
    return user[0] if user else None
def add_theme(user_id, name):
    try:
        connection = sqlite3.connect(DB)
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("SELECT id FROM temi WHERE utente_id = ? AND nome = ?", (user_id, name))
        if cursor.fetchone():
            connection.close()
            return "esistente"
        cursor.execute("INSERT INTO temi (utente_id, nome) VALUES (?, ?)", (user_id, name))
        connection.commit()
        connection.close()
        return "creato"
    except sqlite3.Error:
        return "errore"
def select_theme(user_id):
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("SELECT id, nome FROM temi WHERE utente_id = ?", (user_id,))
    temi = cursor.fetchall()
    connection.close()
    return temi
def delete_theme(tema_id):
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    cursor.execute("DELETE FROM temi WHERE id = ?", (tema_id,))
    connection.commit()
    connection.close()
def save_idea(user_id, tema_id, titolo, descrizione, codice):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("INSERT INTO idee (utente_id, tema_id, titolo, descrizione, codice, data_creazione, data_modifica) VALUES (?, ?, ?, ?, ?, ?, ?)", (user_id, tema_id, titolo, descrizione, codice, now, now))
    connection.commit()
    connection.close()
def update_idea(idea_id, titolo, descrizione, codice):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("UPDATE idee SET titolo = ?, descrizione = ?, codice = ?, data_modifica = ? WHERE id = ?", (titolo, descrizione, codice, now, idea_id))
    connection.commit()
    connection.close()
def delete_idea(idea_id):
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    cursor.execute("DELETE FROM idee WHERE id = ?", (idea_id,))
    connection.commit()
    connection.close()
def select_filtered_ideas(user_id, temi_ids, ordine_data):
    connection = sqlite3.connect(DB)
    cursor = connection.cursor()
    query = "SELECT id, titolo, descrizione, codice, data_creazione, data_modifica, tema_id FROM idee WHERE utente_id = ?"
    params = [user_id]
    if temi_ids:
        data_placeholder = ','.join('?' for _ in temi_ids)
        query += f" AND tema_id IN ({data_placeholder})"
        params.extend(temi_ids)
    if "Modifica (Più recenti)" in ordine_data:
        query += " ORDER BY data_modifica DESC"
    elif "Modifica (Meno recenti)" in ordine_data:
        query += " ORDER BY data_modifica ASC"
    elif "Creazione (Più recenti)" in ordine_data:
        query += " ORDER BY data_creazione DESC"
    elif "Creazione (Meno recenti)" in ordine_data:
        query += " ORDER BY data_creazione ASC"
    cursor.execute(query, params)
    idee = cursor.fetchall()
    connection.close()
    return idee
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")
class LoginWindow(ctk.CTkFrame):
    def __init__(self, parent, on_login_success):
        super().__init__(parent, fg_color="transparent")
        self.on_login_success = on_login_success
        self.pack(expand=True)
        self.label_title = ctk.CTkLabel(self, text="Accedi al Manager Idee", font=ctk.CTkFont(size=24, weight="bold"), text_color="#F39C12")
        self.label_title.pack(pady=30)
        self.entry_user = ctk.CTkEntry(self, placeholder_text="Username", width=300, height=40)
        self.entry_user.pack(pady=10)
        self.entry_pass = ctk.CTkEntry(self, placeholder_text="Password", show="*", width=300, height=40)
        self.entry_pass.pack(pady=10)
        self.btn_login = ctk.CTkButton(self, text="Accedi", width=300, height=40, fg_color="#2980B9", hover_color="#1F618D", command=self.effettua_login)
        self.btn_login.pack(pady=10)
        self.btn_register = ctk.CTkButton(self, text="Registrati", width=300, height=40, fg_color="#27AE60", hover_color="#1E8449", command=self.effettua_registrazione)
        self.btn_register.pack(pady=5)
    def effettua_login(self):
        u = self.entry_user.get().strip()
        p = self.entry_pass.get().strip()
        if not u or not p:
            messagebox.showwarning("Errore", "Compila tutti i campi!")
            return
        uid = login_user(u, p)
        if uid:
            pacifica_vecchi_dati(uid)
            self.on_login_success(uid, u)
        else:
            messagebox.showerror("Errore", "Credenziali errate!")
    def effettua_registrazione(self):
        u = self.entry_user.get().strip()
        p = self.entry_pass.get().strip()
        if not u or not p:
            messagebox.showwarning("Errore", "Compila tutti i campi per registrarti!")
            return
        if register_user(u, p):
            messagebox.showinfo("Successo", "Account creato! Ora puoi accedere.")
        else:
            messagebox.showerror("Errore", "Questo Username esiste già!")
class AppIdee(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Manager Idee con Interprete Python Integrato")
        self.geometry("1200x850")
        self.user_id = None
        self.username = ""
        self.login_frame = LoginWindow(self, self.avvia_applicazione_principale)
    def avvia_applicazione_principale(self, uid, username):
        self.user_id = uid
        self.username = username
        self.login_frame.pack_forget()
        self.idea_selezionata_id = None
        self.temi_selezionati_dict = {}
        self.mappa_nomi_temi = {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=3)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar_frame = ctk.CTkFrame(self, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.label_user = ctk.CTkLabel(self.sidebar_frame, text=f"Account: {self.username.upper()}", font=ctk.CTkFont(size=12, weight="bold"), text_color="#2980B9")
        self.label_user.pack(pady=(10, 0), padx=10, anchor="w")
        self.label_temi = ctk.CTkLabel(self.sidebar_frame, text="I Tuoi Temi", font=ctk.CTkFont(size=20, weight="bold"))
        self.label_temi.pack(pady=15, padx=10)
        self.entry_nuovo_tema = ctk.CTkEntry(self.sidebar_frame, placeholder_text="Es. Automation, Web...")
        self.entry_nuovo_tema.pack(pady=5, padx=10, fill="x")
        self.btn_aggiungi_tema = ctk.CTkButton(self.sidebar_frame, text="Aggiungi Tema", command=self.aggiungi_tema_gui)
        self.btn_aggiungi_tema.pack(pady=5, padx=10, fill="x")
        self.lista_temi_frame = ctk.CTkScrollableFrame(self.sidebar_frame, label_text="Filtra per uno o più Temi")
        self.lista_temi_frame.pack(pady=15, padx=10, fill="both", expand=True)
        self.content_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.label_titolo_tema = ctk.CTkLabel(self.content_frame, text="Gestione Idee e Script Python", font=ctk.CTkFont(size=18, weight="bold"))
        self.label_titolo_tema.pack(pady=10, padx=10, anchor="w")
        self.label_assegna_tema = ctk.CTkLabel(self.content_frame, text="Assegna a un tema (obbligatorio per salvare):")
        self.label_assegna_tema.pack(padx=10, anchor="w")
        self.option_assegna_tema = ctk.CTkOptionMenu(self.content_frame, values=[])
        self.option_assegna_tema.pack(pady=5, padx=10, fill="x")
        self.entry_titolo_idea = ctk.CTkEntry(self.content_frame, placeholder_text="Titolo dello script o dell'idea")
        self.entry_titolo_idea.pack(pady=5, padx=10, fill="x")
        self.txt_descrizione = ctk.CTkTextbox(self.content_frame, height=80, text_color="gray")
        self.txt_descrizione.insert("0.0", "Descrizione del programma...")
        self.txt_descrizione.pack(pady=5, padx=10, fill="x")
        self.txt_descrizione.bind("<FocusIn>", lambda event: self.rimuovi_placeholder(self.txt_descrizione, "Descrizione del programma..."))
        self.txt_descrizione.bind("<FocusOut>", lambda event: self.inserisci_placeholder(self.txt_descrizione, "Descrizione del programma..."))
        self.txt_codice = ctk.CTkTextbox(self.content_frame, height=160, font=("Courier New", 12), text_color="gray")
        self.txt_codice.insert("0.0", "Inserisci qui il tuo codice Python (es. print('Ciao!'))")
        self.txt_codice.pack(pady=5, padx=10, fill="x")
        self.txt_codice.bind("<FocusIn>", lambda event: self.rimuovi_placeholder(self.txt_codice, "Inserisci qui il tuo codice Python (es. print('Ciao!'))"))
        self.txt_codice.bind("<FocusOut>", lambda event: self.inserisci_placeholder(self.txt_codice, "Inserisci qui il tuo codice Python (es. print('Ciao!'))"))
        self.action_buttons_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.action_buttons_frame.pack(pady=5, padx=10, fill="x")
        self.btn_esegui_codice = ctk.CTkButton(self.action_buttons_frame, text="▶ Esegui Codice", fg_color="#27AE60", hover_color="#1E8449", command=self.avvia_esecuzione_codice)
        self.btn_esegui_codice.pack(side="left", padx=5)
        self.btn_salva_idea = ctk.CTkButton(self.action_buttons_frame, text="Salva Idea", fg_color="#2980B9", hover_color="#1F618D", command=self.salva_idea_gui)
        self.btn_salva_idea.pack(side="right", padx=5)
        self.label_output = ctk.CTkLabel(self.content_frame, text="Console Output (Motore Locale Integrato):", font=ctk.CTkFont(weight="bold"))
        self.label_output.pack(padx=10, anchor="w", pady=(10,0))
        self.txt_output = ctk.CTkTextbox(self.content_frame, height=120, font=("Courier New", 11), fg_color="#000000", text_color="#00FF00")
        self.txt_output.insert("0.0", "In attesa di esecuzione...")
        self.txt_output.configure(state="disabled")
        self.txt_output.pack(pady=5, padx=10, fill="x")
        self.filter_bar_frame = ctk.CTkFrame(self.content_frame, fg_color="gray20", height=50)
        self.filter_bar_frame.pack(pady=(15, 5), padx=10, fill="x")
        self.label_ordina = ctk.CTkLabel(self.filter_bar_frame, text="Ordina per:", font=ctk.CTkFont(weight="bold"), text_color="white")
        self.label_ordina.pack(side="left", padx=10, pady=10)
        self.combo_ordine_data = ctk.CTkComboBox(self.filter_bar_frame, values=["Modifica (Più recenti)", "Modifica (Meno recenti)", "Creazione (Più recenti)", "Creazione (Meno recenti)"])
        self.combo_ordine_data.pack(side="left", padx=5, pady=10)
        self.combo_ordine_data.set("Modifica (Più recenti)")
        self.btn_applica_filtro = ctk.CTkButton(self.filter_bar_frame, text="Applica Filtro", fg_color="#2980B9", hover_color="#1F618D", width=140, command=self.aggiorna_lista_idee_gui)
        self.btn_applica_filtro.pack(side="left", padx=10, pady=10)
        self.lista_idee_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.lista_idee_frame.pack(pady=5, padx=10, fill="both", expand=True)
        self.aggiorna_lista_temi_gui()
    def rimuovi_placeholder(self, textbox, placeholder_text):
        testo_corrente = textbox.get("0.0", "end").strip()
        if testo_corrente == placeholder_text:
            textbox.delete("0.0", "end")
            textbox.configure(text_color="white")
    def inserisci_placeholder(self, textbox, placeholder_text):
        testo_corrente = textbox.get("0.0", "end").strip()
        if not testo_corrente:
            textbox.delete("0.0", "end")
            textbox.insert("0.0", placeholder_text)
            textbox.configure(text_color="gray")
    def avvia_esecuzione_codice(self):
        threading.Thread(target=self.esegui_codice_process, daemon=True).start()
    def custom_input(self, prompt=""):
        if prompt:
            sys.stdout.write(str(prompt))
        dialog = ctk.CTkInputDialog(text=str(prompt) if prompt else "Inserisci un valore:", title="Input Richiesto")
        valore = dialog.get_input()
        if valore is None:
            return ""
        sys.stdout.write(valore + "\n")
        return valore
    def esegui_codice_process(self):
        codice_da_eseguire = self.txt_codice.get("0.0", "end").strip()
        placeholder = "Inserisci qui il tuo codice Python (es. print('Ciao!'))"
        if not codice_da_eseguire or codice_da_eseguire == placeholder:
            self.scrivi_in_console("Errore: Nessun codice da eseguire!", "red")
            return
        self.scrivi_in_console("Esecuzione in corso...\n", "yellow")
        vecchio_stdout = sys.stdout
        vecchio_stderr = sys.stderr
        output_catturato = io.StringIO()
        sys.stdout = output_catturato
        sys.stderr = output_catturato
        try:
            custom_builtins = __builtins__.copy() if isinstance(__builtins__, dict) else __builtins__.__dict__.copy()
            custom_builtins["input"] = self.custom_input
            valore_locali = {}
            exec(codice_da_eseguire, {"__builtins__": custom_builtins}, valore_locali)
            sys.stdout = vecchio_stdout
            sys.stderr = vecchio_stderr
            risultato = output_catturato.getvalue()
            if not risultato.strip():
                risultato = "[Codice eseguito con successo senza alcuna istruzione 'print']"
            self.scrivi_in_console(risultato, "#00FF00")
        except Exception as e:
            sys.stdout = vecchio_stdout
            sys.stderr = vecchio_stderr
            self.scrivi_in_console(f"[Errore di Sintassi/Runtime Python]:\n{str(e)}", "#FF3333")
    def scrivi_in_console(self, testo, colore):
        self.txt_output.configure(state="normal", text_color=colore)
        self.txt_output.delete("0.0", "end")
        self.txt_output.insert("0.0", testo)
        self.txt_output.configure(state="disabled")
    def aggiorna_lista_temi_gui(self):
        vecchi_selezionati = {id_t: var.get() for id_t, var in self.temi_selezionati_dict.items()}
        for widget in self.lista_temi_frame.winfo_children():
            widget.destroy()
        temi = select_theme(self.user_id)
        nomi_option_menu = []
        nuova_mappa = {}
        self.temi_selezionati_dict = {}
        for id_tema, nome_tema in temi:
            nuova_mappa[id_tema] = nome_tema
            nomi_option_menu.append(nome_tema)
            row_frame = ctk.CTkFrame(self.lista_temi_frame, fg_color="transparent")
            row_frame.pack(fill="x", pady=2)
            valore_iniziale = vecchi_selezionati.get(id_tema, False)
            valore_check = ctk.BooleanVar(value=valore_iniziale)
            self.temi_selezionati_dict[id_tema] = valore_check
            chk = ctk.CTkCheckBox(row_frame, text=nome_tema, variable=valore_check, command=self.aggiorna_lista_idee_gui)
            chk.pack(side="left", padx=5)
            btn_del = ctk.CTkButton(row_frame, text="X", width=20, height=20, fg_color="#C0392B", hover_color="#922B21", command=lambda i=id_tema: self.elimina_tema_gui(i))
            btn_del.pack(side="right", padx=5)
        self.mappa_nomi_temi = nuova_mappa
        if hasattr(self.option_assegna_tema, "_dropdown_menu"):
            self.option_assegna_tema._dropdown_menu.delete(0, "end")
        self.option_assegna_tema.configure(values=nomi_option_menu)
        if nomi_option_menu:
            if self.option_assegna_tema.get() not in nomi_option_menu:
                self.option_assegna_tema.set(nomi_option_menu[0])
        else:
            self.option_assegna_tema.set("")
        self.aggiorna_lista_idee_gui()
    def aggiungi_tema_gui(self):
        nome = self.entry_nuovo_tema.get().strip()
        if not nome:
            messagebox.showwarning("Errore", "Inserisci un nome valido per il tema!")
            return 
        risultato = add_theme(self.user_id, nome)
        if risultato == "creato":
            self.entry_nuovo_tema.delete(0, 'end')
            self.aggiorna_lista_temi_gui()
        elif risultato == "esistente":
            messagebox.showerror("Errore", "Questo tema esiste già per la tua utenza!")
        else:
            messagebox.showerror("Errore", "Errore durante il salvataggio del tema.")
    def elimina_tema_gui(self, id_tema):
        conferma = messagebox.askyesno("Conferma", "Sei sicuro? Eliminando il tema cancellerai anche tutte le idee associate!")
        if conferma:
            delete_theme(id_tema)
            if self.idea_selezionata_id:
                self.idea_selezionata_id = None
                self.btn_salva_idea.configure(text="Salva Idea", fg_color="#2980B9", hover_color="#1F618D")
            self.aggiorna_lista_temi_gui()
    def elimina_idea_gui(self, id_idea):
        if messagebox.askyesno("Conferma", "Sei sicuro di voler eliminare questa idea?"):
            delete_idea(id_idea)
            if self.idea_selezionata_id == id_idea:
                self.idea_selezionata_id = None
                self.btn_salva_idea.configure(text="Salva Idea", fg_color="#2980B9", hover_color="#1F618D")
                self.entry_titolo_idea.delete(0, 'end')
                self.txt_descrizione.delete("0.0", "end")
                self.txt_descrizione.insert("0.0", "Descrizione del programma...")
                self.txt_descrizione.configure(text_color="gray")
                self.txt_codice.delete("0.0", "end")
                self.txt_codice.insert("0.0", "Inserisci qui il tuo codice Python (es. print('Ciao!'))")
                self.txt_codice.configure(text_color="gray")
            self.aggiorna_lista_idee_gui()
    def carica_idea_per_modifica(self, id_idea, titolo, desc, cod, tema_id):
        self.idea_selezionata_id = id_idea
        self.entry_titolo_idea.delete(0, 'end')
        self.entry_titolo_idea.insert(0, titolo)
        if tema_id in self.mappa_nomi_temi:
            self.option_assegna_tema.set(self.mappa_nomi_temi[tema_id])
        self.txt_descrizione.delete("0.0", "end")
        if desc:
            self.txt_descrizione.insert("0.0", desc)
            self.txt_descrizione.configure(text_color="white")
        else:
            self.txt_descrizione.insert("0.0", "Descrizione del programma...")
            self.txt_descrizione.configure(text_color="gray")
        self.txt_codice.delete("0.0", "end")
        if cod:
            self.txt_codice.insert("0.0", cod)
            self.txt_codice.configure(text_color="white")
        else:
            self.txt_codice.insert("0.0", "Inserisci qui il tuo codice Python (es. print('Ciao!'))")
            self.txt_codice.configure(text_color="gray")
        self.btn_salva_idea.configure(text="Aggiorna Idea", fg_color="#D35400", hover_color="#A04000")
    def salva_idea_gui(self):
        nome_tema_scelto = self.option_assegna_tema.get()
        if not nome_tema_scelto:
            messagebox.showwarning("Errore", "Devi creare e selezionare un tema prima di salvare un'idea!")
            return
        tema_id_scelto = None
        for k, v in self.mappa_nomi_temi.items():
            if v == nome_tema_scelto:
                tema_id_scelto = k
                break
        if tema_id_scelto is None:
            messagebox.showerror("Errore", "Il tema selezionato non è valido.")
            return
        titolo = self.entry_titolo_idea.get().strip()
        descrizione = self.txt_descrizione.get("0.0", "end").strip()
        codice = self.txt_codice.get("0.0", "end").strip()
        if descrizione == "Descrizione del programma...":
            descrizione = ""
        if codice == "Inserisci qui il tuo codice Python (es. print('Ciao!'))":
            codice = ""
        if not titolo:
            messagebox.showwarning("Errore", "Il titolo dell'idea è obbligatorio.")
            return 
        if self.idea_selezionata_id is not None:
            update_idea(self.idea_selezionata_id, titolo, descrizione, codice)
            self.idea_selezionata_id = None
            self.btn_salva_idea.configure(text="Salva Idea", fg_color="#2980B9", hover_color="#1F618D")
        else:
            save_idea(self.user_id, tema_id_scelto, titolo, descrizione, codice)
        self.entry_titolo_idea.delete(0, 'end')
        self.txt_descrizione.delete("0.0", "end")
        self.txt_descrizione.insert("0.0", "Descrizione del programma...")
        self.txt_descrizione.configure(text_color="gray")
        self.txt_codice.delete("0.0", "end")
        self.txt_codice.insert("0.0", "Inserisci qui il tuo codice Python (es. print('Ciao!'))")
        self.txt_codice.configure(text_color="gray")
        self.aggiorna_lista_idee_gui()
    def aggiorna_lista_idee_gui(self):
        for widget in self.lista_idee_frame.winfo_children():
            widget.destroy()
        temi_scelti_ids = [id_t for id_t, var in self.temi_selezionati_dict.items() if var.get()]
        ordine = self.combo_ordine_data.get()
        idee = select_filtered_ideas(self.user_id, temi_scelti_ids, ordine)
        for id_idea, titolo, desc, cod, data_c, data_m, t_id in idee:
            box = ctk.CTkFrame(self.lista_idee_frame, fg_color="#1A1A1A")
            box.pack(pady=5, fill="x", padx=5)
            header_frame = ctk.CTkFrame(box, fg_color="transparent")
            header_frame.pack(fill="x", padx=10, pady=5)
            nome_t = self.mappa_nomi_temi.get(t_id, "Sconosciuto").upper()
            lbl_titolo = ctk.CTkLabel(header_frame, text=f"[{nome_t}] {titolo}", font=ctk.CTkFont(weight="bold", size=14), text_color="#F39C12")
            lbl_titolo.pack(side="left", anchor="w")
            btn_elimina = ctk.CTkButton(header_frame, text="Elimina", width=70, height=24, fg_color="#C0392B", hover_color="#922B21", command=lambda i=id_idea: self.elimina_idea_gui(i))
            btn_elimina.pack(side="right", padx=(5, 0))
            btn_modifica = ctk.CTkButton(header_frame, text="Modifica", width=70, height=24, fg_color="#2980B9", hover_color="#1F618D", command=lambda i=id_idea, t=titolo, d=desc, c=cod, t_id=t_id: self.carica_idea_per_modifica(i, t, d, c, t_id))
            btn_modifica.pack(side="right")
            lbl_date = ctk.CTkLabel(box, text=f"Creato il: {data_c}  |  Ultima modifica: {data_m}", font=ctk.CTkFont(size=10), text_color="#A0A0A0")
            lbl_date.pack(anchor="w", padx=10, pady=(0, 5))
            lbl_desc = ctk.CTkLabel(box, text=desc, wraplength=500, justify="left", text_color="#FFFFFF")
            lbl_desc.pack(anchor="w", padx=10, pady=2)
            if cod and cod != "Inserisci qui il tuo codice Python (es. print('Ciao!'))":
                lbl_cod = ctk.CTkTextbox(box, height=80, font=("Courier New", 11), fg_color="gray10", text_color="white")
                lbl_cod.insert("0.0", cod)
                lbl_cod.configure(state="disabled")
                lbl_cod.pack(fill="x", padx=10, pady=5)
if __name__ == "__main__":
    db_start()
    app = AppIdee()
    app.mainloop()