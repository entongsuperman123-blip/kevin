import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import mysql.connector
from datetime import date, datetime
import json
import csv
import os

# ============================================================
# QUEUE MANAGEMENT SYSTEM - SINGLE FILE
# Install:
# pip install mysql-connector-python openpyxl reportlab
# ============================================================

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "db_manajemen_antrian"
}

BG = "#0b1220"
SIDEBAR = "#111c31"
PANEL = "#17243a"
CARD = "#1c2c45"
BLUE = "#3b82f6"
CYAN = "#22d3ee"
GREEN = "#22c55e"
ORANGE = "#f59e0b"
RED = "#ef4444"
WHITE = "#f8fafc"
MUTED = "#9fb0c8"


def koneksi(with_db=True):
    cfg = DB_CONFIG.copy()
    if not with_db:
        cfg.pop("database")
    return mysql.connector.connect(**cfg)


def setup_database():
    db = koneksi(False)
    cur = db.cursor()
    cur.execute("CREATE DATABASE IF NOT EXISTS db_manajemen_antrian")
    cur.close()
    db.close()

    db = koneksi()
    cur = db.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS loket (
            id_loket INT AUTO_INCREMENT PRIMARY KEY,
            nama_loket VARCHAR(50) NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS petugas (
            id_petugas INT AUTO_INCREMENT PRIMARY KEY,
            nama_petugas VARCHAR(100) NOT NULL,
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS data_antrian (
            id_antrian INT AUTO_INCREMENT PRIMARY KEY,
            nomor INT NOT NULL,
            tanggal DATE NOT NULL,
            nama VARCHAR(100) NOT NULL,
            keperluan VARCHAR(150),
            status VARCHAR(20) DEFAULT 'Menunggu',
            waktu_ambil DATETIME DEFAULT CURRENT_TIMESTAMP,
            waktu_panggil DATETIME NULL,
            loket_id INT NULL,
            petugas_id INT NULL,
            UNIQUE KEY nomor_harian (tanggal, nomor),
            FOREIGN KEY (loket_id) REFERENCES loket(id_loket),
            FOREIGN KEY (petugas_id) REFERENCES petugas(id_petugas)
        )
    """)
    cur.execute("SELECT id_petugas FROM petugas WHERE username='admin'")
    if cur.fetchone():
        cur.execute("""
            UPDATE petugas SET nama_petugas='Administrator',
            password='admin123' WHERE username='admin'
        """)
    else:
        cur.execute("""
            INSERT INTO petugas(nama_petugas,username,password)
            VALUES('Administrator','admin','admin123')
        """)
    cur.execute("SELECT COUNT(*) FROM loket")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO loket(nama_loket) VALUES('Loket 1')")
    db.commit()
    cur.close()
    db.close()


def db_rows(sql, params=()):
    db = koneksi()
    cur = db.cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    db.close()
    return rows


def db_exec(sql, params=()):
    db = koneksi()
    cur = db.cursor()
    cur.execute(sql, params)
    db.commit()
    result = cur.lastrowid
    cur.close()
    db.close()
    return result


# ----------------------- ANIMATED LOGIN -----------------------

class Login:
    def __init__(self, root):
        self.root = root
        self.root.title("QueueFlow | Login")
        self.root.geometry("1050x650")
        self.root.minsize(900, 580)
        self.root.configure(bg=BG)

        self.canvas = tk.Canvas(root, bg="#081426", highlightthickness=0)
        self.canvas.place(relwidth=1, relheight=1)
        self.particles = []
        self.lines = []
        self._make_animation()

        card = tk.Frame(root, bg="#f8fafc", padx=42, pady=38)
        card.place(relx=0.70, rely=0.50, anchor="center", width=390, height=465)

        tk.Label(card, text="QUEUEFLOW", bg="#f8fafc", fg="#1d4ed8",
                 font=("Arial", 12, "bold")).pack(anchor="w")
        tk.Label(card, text="Selamat datang!", bg="#f8fafc", fg="#0f172a",
                 font=("Arial", 25, "bold")).pack(anchor="w", pady=(18, 4))
        tk.Label(card, text="Masuk untuk mengelola pelayanan antrian.",
                 bg="#f8fafc", fg="#64748b", font=("Arial", 10)).pack(anchor="w", pady=(0, 25))

        tk.Label(card, text="USERNAME", bg="#f8fafc", fg="#334155",
                 font=("Arial", 9, "bold")).pack(anchor="w", pady=(5, 7))
        self.username = tk.Entry(card, font=("Arial", 12), relief="solid", bd=1)
        self.username.pack(fill="x", ipady=10)

        tk.Label(card, text="PASSWORD", bg="#f8fafc", fg="#334155",
                 font=("Arial", 9, "bold")).pack(anchor="w", pady=(18, 7))
        self.password = tk.Entry(card, font=("Arial", 12), show="*", relief="solid", bd=1)
        self.password.pack(fill="x", ipady=10)

        self.show_pass = tk.BooleanVar(value=False)
        tk.Checkbutton(card, text="Tampilkan password", variable=self.show_pass,
                       command=self.toggle_password, bg="#f8fafc", fg="#475569",
                       activebackground="#f8fafc").pack(anchor="w", pady=10)

        tk.Button(card, text="MASUK KE DASHBOARD", command=self.login,
                  bg="#2563eb", fg="white", activebackground="#1d4ed8",
                  activeforeground="white", relief="flat", font=("Arial", 10, "bold"),
                  cursor="hand2", pady=13).pack(fill="x", pady=(15, 12))
        tk.Label(card, text="Default: admin  /  admin123",
                 bg="#f8fafc", fg="#94a3b8", font=("Arial", 9)).pack(anchor="w")

        tk.Label(root, text="QUEUEFLOW", bg="#081426", fg="white",
                 font=("Arial", 30, "bold")).place(relx=.08, rely=.28)
        tk.Label(root, text="SMART QUEUE MANAGEMENT SYSTEM",
                 bg="#081426", fg="#67e8f9", font=("Arial", 10, "bold")).place(relx=.08, rely=.36)
        tk.Label(root, text="Pelayanan lebih cepat, tertata,\ndan mudah dipantau.",
                 bg="#081426", fg="#cbd5e1", font=("Arial", 15),
                 justify="left").place(relx=.08, rely=.43)

        self.password.bind("<Return>", lambda e: self.login())
        self.username.bind("<Return>", lambda e: self.password.focus())

    def _make_animation(self):
        w, h = 1050, 650
        for i in range(34):
            x = (i * 83) % w
            y = (i * 47) % h
            r = 2 + (i % 3)
            item = self.canvas.create_oval(x-r, y-r, x+r, y+r,
                                           fill="#164e80", outline="")
            self.particles.append((item, (i % 5) + 1, (i % 3) - 1))
        for i in range(7):
            y = 70 + i * 78
            item = self.canvas.create_line(-200, y, 250, y-90,
                                           fill="#102d50", width=2)
            self.lines.append(item)
        self._animate()

    def _animate(self):
        for item, dx, dy in self.particles:
            self.canvas.move(item, dx, dy)
            x1, y1, x2, y2 = self.canvas.coords(item)
            if x1 > 1055:
                self.canvas.move(item, -1080, 0)
            if y1 < -5 or y2 > 655:
                self.canvas.move(item, 0, -dy * 2)
        for item in self.lines:
            self.canvas.move(item, 2, 0)
            x1, y1, x2, y2 = self.canvas.coords(item)
            if x1 > 1100:
                self.canvas.move(item, -1350, 0)
        self.root.after(35, self._animate)

    def toggle_password(self):
        self.password.config(show="" if self.show_pass.get() else "*")

    def login(self):
        username = self.username.get().strip()
        password = self.password.get()
        if not username or not password:
            messagebox.showwarning("Login", "Username dan password wajib diisi.")
            return
        try:
            rows = db_rows("""
                SELECT id_petugas,nama_petugas FROM petugas
                WHERE username=%s AND password=%s
            """, (username, password))
            if not rows:
                messagebox.showerror("Login gagal", "Username atau password salah.")
                return
            pid, nama = rows[0]["id_petugas"], rows[0]["nama_petugas"]
            for widget in self.root.winfo_children():
                widget.destroy()
            App(self.root, pid, nama)
        except mysql.connector.Error as e:
            messagebox.showerror("Database", str(e))


# ----------------------- MAIN APP -----------------------

class App:
    def __init__(self, root, petugas_id, nama_petugas):
        self.root = root
        self.petugas_id = petugas_id
        self.nama_petugas = nama_petugas
        self.root.title("QueueFlow | Dashboard")
        self.root.geometry("1250x780")
        self.root.minsize(1050, 650)
        self.root.configure(bg=BG)
        self._style()
        self._build()
        self.refresh_all()

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#17243a", foreground=WHITE,
                        fieldbackground="#17243a", rowheight=32, borderwidth=0,
                        font=("Arial", 10))
        style.configure("Treeview.Heading", background="#243650",
                        foreground=WHITE, font=("Arial", 10, "bold"), relief="flat")
        style.map("Treeview", background=[("selected", "#1d4ed8")],
                  foreground=[("selected", "white")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=[16, 9], background="#243650",
                        foreground=WHITE, font=("Arial", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", BLUE)])

    def _button(self, parent, text, command, color=BLUE):
        return tk.Button(parent, text=text, command=command, bg=color, fg="white",
                         activebackground=color, activeforeground="white",
                         relief="flat", padx=12, pady=9, cursor="hand2",
                         font=("Arial", 9, "bold"))

    def _build(self):
        self.sidebar = tk.Frame(self.root, bg=SIDEBAR, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(self.sidebar, text="QUEUEFLOW", bg=SIDEBAR, fg="white",
                 font=("Arial", 19, "bold")).pack(anchor="w", padx=22, pady=(28, 3))
        tk.Label(self.sidebar, text="MANAGEMENT SYSTEM", bg=SIDEBAR, fg=CYAN,
                 font=("Arial", 8, "bold")).pack(anchor="w", padx=23, pady=(0, 30))

        self._button(self.sidebar, "▦  Dashboard", self.show_dashboard, "#243b5a").pack(fill="x", padx=14, pady=5)
        self._button(self.sidebar, "＋  Ambil Antrian", self.ambil_antrian, "#243b5a").pack(fill="x", padx=14, pady=5)
        self._button(self.sidebar, "⇧  Panggil Berikutnya", self.panggil, "#243b5a").pack(fill="x", padx=14, pady=5)
        self._button(self.sidebar, "▤  Riwayat Pelayanan", self.show_history, "#243b5a").pack(fill="x", padx=14, pady=5)

        tk.Label(self.sidebar, text="TOOLS & LAPORAN", bg=SIDEBAR, fg="#7186a5",
                 font=("Arial", 8, "bold")).pack(anchor="w", padx=22, pady=(25, 8))
        self._button(self.sidebar, "⇩  Ekspor Excel", self.export_excel, "#1e3a5f").pack(fill="x", padx=14, pady=4)
        self._button(self.sidebar, "▧  Laporan PDF", self.export_pdf, "#1e3a5f").pack(fill="x", padx=14, pady=4)
        self._button(self.sidebar, "◈  Backup Database", self.backup, "#1e3a5f").pack(fill="x", padx=14, pady=4)
        self._button(self.sidebar, "↻  Restore Database", self.restore, "#1e3a5f").pack(fill="x", padx=14, pady=4)

        tk.Frame(self.sidebar, bg=SIDEBAR).pack(fill="both", expand=True)
        tk.Label(self.sidebar, text=self.nama_petugas, bg=SIDEBAR, fg=WHITE,
                 font=("Arial", 10, "bold")).pack(anchor="w", padx=20, pady=(5, 2))
        self._button(self.sidebar, "Keluar / Logout", self.logout, "#7f1d1d").pack(fill="x", padx=14, pady=(5, 20))

        self.content = tk.Frame(self.root, bg=BG)
        self.content.pack(side="right", fill="both", expand=True)

        top = tk.Frame(self.content, bg=BG)
        top.pack(fill="x", padx=28, pady=(22, 12))
        self.page_title = tk.Label(top, text="Dashboard Overview", bg=BG, fg=WHITE,
                                   font=("Arial", 22, "bold"))
        self.page_title.pack(side="left")
        tk.Label(top, text=datetime.now().strftime("%d %B %Y"),
                 bg=BG, fg=MUTED, font=("Arial", 10)).pack(side="right", pady=8)

        self.body = tk.Frame(self.content, bg=BG)
        self.body.pack(fill="both", expand=True, padx=25, pady=8)

        self.show_dashboard()

    def clear_body(self):
        for w in self.body.winfo_children():
            w.destroy()

    def card(self, parent, title, value, color):
        box = tk.Frame(parent, bg=CARD, padx=18, pady=16,
                       highlightthickness=1, highlightbackground="#293d5a")
        tk.Label(box, text=title.upper(), bg=CARD, fg=MUTED,
                 font=("Arial", 9, "bold")).pack(anchor="w")
        tk.Label(box, text=str(value), bg=CARD, fg=color,
                 font=("Arial", 27, "bold")).pack(anchor="w", pady=(9, 0))
        return box

    def show_dashboard(self):
        self.page_title.config(text="Dashboard Overview")
        self.clear_body()
        try:
            data = db_rows("""
                SELECT
                    COUNT(*) total,
                    SUM(status='Menunggu') menunggu,
                    SUM(status='Dipanggil') dipanggil,
                    SUM(status='Selesai') selesai
                FROM data_antrian WHERE tanggal=CURDATE()
            """)[0]
            vals = [data["total"] or 0, data["menunggu"] or 0,
                    data["dipanggil"] or 0, data["selesai"] or 0]
        except mysql.connector.Error as e:
            messagebox.showerror("Database", str(e))
            return

        stats = tk.Frame(self.body, bg=BG)
        stats.pack(fill="x", pady=(5, 18))
        for title, value, color in [
            ("Total Antrian", vals[0], CYAN),
            ("Menunggu", vals[1], ORANGE),
            ("Dipanggil", vals[2], BLUE),
            ("Selesai", vals[3], GREEN)
        ]:
            c = self.card(stats, title, value, color)
            c.pack(side="left", fill="both", expand=True, padx=6)

        middle = tk.Frame(self.body, bg=BG)
        middle.pack(fill="both", expand=True)

        chart_box = tk.Frame(middle, bg=PANEL, padx=18, pady=16)
        chart_box.pack(side="left", fill="both", expand=True, padx=(6, 10))
        tk.Label(chart_box, text="STATISTIK ANTRIAN HARI INI",
                 bg=PANEL, fg=WHITE, font=("Arial", 12, "bold")).pack(anchor="w")
        self.draw_chart(chart_box, vals)

        right = tk.Frame(middle, bg=PANEL, padx=18, pady=16, width=300)
        right.pack(side="right", fill="y", padx=(10, 6))
        right.pack_propagate(False)
        tk.Label(right, text="NOMOR DIPANGGIL", bg=PANEL, fg=MUTED,
                 font=("Arial", 9, "bold")).pack(pady=(12, 8))
        now = db_rows("""
            SELECT nomor,nama FROM data_antrian
            WHERE tanggal=CURDATE() AND status='Dipanggil' LIMIT 1
        """)
        tk.Label(right, text=f"A{now[0]['nomor']:03d}" if now else "---",
                 bg=PANEL, fg=CYAN, font=("Arial", 38, "bold")).pack()
        tk.Label(right, text=now[0]["nama"] if now else "Belum ada panggilan",
                 bg=PANEL, fg=WHITE, font=("Arial", 11)).pack(pady=5)
        self._button(right, "PANGGIL BERIKUTNYA", self.panggil, GREEN).pack(fill="x", pady=(25, 8))
        self._button(right, "AMBIL ANTRIAN BARU", self.ambil_antrian, BLUE).pack(fill="x")

        recent_box = tk.Frame(self.body, bg=PANEL, padx=14, pady=12)
        recent_box.pack(fill="both", expand=True, padx=6, pady=(16, 5))
        tk.Label(recent_box, text="ANTRIAN TERBARU HARI INI",
                 bg=PANEL, fg=WHITE, font=("Arial", 11, "bold")).pack(anchor="w", pady=(0, 8))
        self.tree = self.make_tree(recent_box, height=5)
        self.load_tree(self.tree, self.get_today())

    def draw_chart(self, parent, vals):
        canvas = tk.Canvas(parent, bg=PANEL, height=245, highlightthickness=0)
        canvas.pack(fill="both", expand=True, pady=8)
        canvas.update_idletasks()
        w = max(canvas.winfo_width(), 450)
        h = 235
        labels = ["Total", "Menunggu", "Dipanggil", "Selesai"]
        colors = [CYAN, ORANGE, BLUE, GREEN]
        maxv = max(vals + [1])
        base = 195
        barw = 55
        gap = 45
        start = 38
        for i, (label, val, color) in enumerate(zip(labels, vals, colors)):
            x = start + i * (barw + gap)
            bh = max(4, int((val / maxv) * 145))
            canvas.create_line(15, base, w-15, base, fill="#40536d")
            canvas.create_rectangle(x, base-bh, x+barw, base,
                                    fill=color, outline="")
            canvas.create_text(x+barw/2, base-bh-13, text=str(val),
                               fill=WHITE, font=("Arial", 10, "bold"))
            canvas.create_text(x+barw/2, base+17, text=label,
                               fill=MUTED, font=("Arial", 9))

    def make_tree(self, parent, height=12):
        cols = ("id", "nomor", "nama", "keperluan", "tanggal", "status")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=height)
        heads = ["ID", "Nomor", "Nama Pengunjung", "Keperluan", "Tanggal", "Status"]
        widths = [45, 80, 160, 180, 110, 100]
        for col, head, width in zip(cols, heads, widths):
            tree.heading(col, text=head)
            tree.column(col, width=width, anchor="center")
        tree.pack(fill="both", expand=True)
        return tree

    def get_today(self):
        return db_rows("""
            SELECT * FROM data_antrian
            WHERE tanggal=CURDATE() ORDER BY nomor
        """)

    def load_tree(self, tree, rows):
        for item in tree.get_children():
            tree.delete(item)
        for r in rows:
            tree.insert("", "end", values=(
                r["id_antrian"], f"A{r['nomor']:03d}", r["nama"],
                r["keperluan"], r["tanggal"], r["status"]
            ))

    def show_history(self):
        self.page_title.config(text="Riwayat Pelayanan")
        self.clear_body()
        box = tk.Frame(self.body, bg=PANEL, padx=15, pady=15)
        box.pack(fill="both", expand=True)
        tk.Label(box, text="RIWAYAT PELAYANAN SELESAI",
                 bg=PANEL, fg=WHITE, font=("Arial", 12, "bold")).pack(anchor="w", pady=(0, 12))
        tree = self.make_tree(box, 18)
        rows = db_rows("""
            SELECT * FROM data_antrian
            WHERE status='Selesai' ORDER BY tanggal DESC, nomor DESC
        """)
        self.load_tree(tree, rows)

    def ambil_antrian(self):
        nama = simpledialog.askstring("Antrian Baru", "Nama pengunjung:")
        if not nama or not nama.strip():
            return
        keperluan = simpledialog.askstring("Keperluan", "Keperluan pengunjung:")
        if not keperluan or not keperluan.strip():
            return
        nomor = db_rows("""
            SELECT COALESCE(MAX(nomor),0)+1 nomor FROM data_antrian
            WHERE tanggal=CURDATE()
        """)[0]["nomor"]
        db_exec("""
            INSERT INTO data_antrian(nomor,tanggal,nama,keperluan)
            VALUES(%s,CURDATE(),%s,%s)
        """, (nomor, nama.strip(), keperluan.strip()))
        messagebox.showinfo("Nomor Antrian", f"Nomor Anda A{nomor:03d}")
        self.refresh_all()

    def panggil(self):
        current = db_rows("""
            SELECT * FROM data_antrian
            WHERE tanggal=CURDATE() AND status='Dipanggil' LIMIT 1
        """)
        if current:
            if not messagebox.askyesno("Konfirmasi",
                "Antrian yang sedang dipanggil belum selesai. Selesaikan dan panggil berikutnya?"):
                return
            db_exec("UPDATE data_antrian SET status='Selesai' WHERE id_antrian=%s",
                    (current[0]["id_antrian"],))
        nxt = db_rows("""
            SELECT * FROM data_antrian
            WHERE tanggal=CURDATE() AND status='Menunggu'
            ORDER BY nomor LIMIT 1
        """)
        if not nxt:
            messagebox.showinfo("Antrian", "Tidak ada antrian menunggu.")
            self.refresh_all()
            return
        r = nxt[0]
        db_exec("""
            UPDATE data_antrian SET status='Dipanggil',
            waktu_panggil=NOW(), loket_id=1, petugas_id=%s
            WHERE id_antrian=%s
        """, (self.petugas_id, r["id_antrian"]))
        messagebox.showinfo("Memanggil", f"A{r['nomor']:03d} - {r['nama']}\nSilakan menuju Loket 1.")
        self.refresh_all()

    def selesaikan(self):
        rows = db_rows("""
            SELECT * FROM data_antrian
            WHERE tanggal=CURDATE() AND status='Dipanggil' LIMIT 1
        """)
        if not rows:
            messagebox.showwarning("Info", "Belum ada antrian dipanggil.")
            return
        db_exec("UPDATE data_antrian SET status='Selesai' WHERE id_antrian=%s",
                (rows[0]["id_antrian"],))
        self.refresh_all()
        messagebox.showinfo("Berhasil", "Pelayanan selesai.")

    def selected_row(self):
        if not hasattr(self, "tree") or not self.tree.selection():
            messagebox.showwarning("Pilih data", "Pilih data pada tabel dashboard terlebih dahulu.")
            return None
        return self.tree.item(self.tree.selection()[0])["values"]

    def edit_data(self):
        item = self.selected_row()
        if not item:
            return
        if item[5] != "Menunggu":
            messagebox.showwarning("Tidak dapat diedit", "Hanya antrian menunggu yang dapat diedit.")
            return
        nama = simpledialog.askstring("Edit", "Nama:", initialvalue=item[2])
        if not nama or not nama.strip():
            return
        keperluan = simpledialog.askstring("Edit", "Keperluan:", initialvalue=item[3])
        if not keperluan or not keperluan.strip():
            return
        db_exec("UPDATE data_antrian SET nama=%s,keperluan=%s WHERE id_antrian=%s",
                (nama.strip(), keperluan.strip(), item[0]))
        self.refresh_all()

    def hapus_data(self):
        item = self.selected_row()
        if not item:
            return
        if item[5] == "Dipanggil":
            messagebox.showwarning("Tidak dapat dihapus", "Antrian sedang dipanggil.")
            return
        if messagebox.askyesno("Hapus", "Hapus data antrian terpilih?"):
            db_exec("DELETE FROM data_antrian WHERE id_antrian=%s", (item[0],))
            self.refresh_all()

    def reset_harian(self):
        if messagebox.askyesno("Reset", "Hapus seluruh antrian hari ini?"):
            db_exec("DELETE FROM data_antrian WHERE tanggal=CURDATE()")
            self.refresh_all()

    def export_excel(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
        except ImportError:
            messagebox.showerror("Library belum ada", "Jalankan: pip install openpyxl")
            return
        rows = db_rows("SELECT * FROM data_antrian ORDER BY tanggal DESC,nomor")
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")],
            initialfile="laporan_antrian.xlsx")
        if not path:
            return
        wb = Workbook()
        ws = wb.active
        ws.title = "Data Antrian"
        headers = ["ID", "Nomor", "Tanggal", "Nama", "Keperluan",
                   "Status", "Waktu Ambil", "Waktu Panggil"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1E3A8A")
            cell.alignment = Alignment(horizontal="center")
        for r in rows:
            ws.append([r["id_antrian"], f"A{r['nomor']:03d}", str(r["tanggal"]),
                       r["nama"], r["keperluan"], r["status"],
                       str(r["waktu_ambil"]), str(r["waktu_panggil"] or "")])
        for col, width in {"A":8,"B":12,"C":15,"D":25,"E":28,"F":16,"G":22,"H":22}.items():
            ws.column_dimensions[col].width = width
        wb.save(path)
        messagebox.showinfo("Berhasil", f"Excel berhasil disimpan:\n{path}")

    def export_pdf(self):
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
        except ImportError:
            messagebox.showerror("Library belum ada", "Jalankan: pip install reportlab")
            return
        rows = db_rows("SELECT * FROM data_antrian ORDER BY tanggal DESC,nomor")
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
            initialfile="laporan_antrian.pdf")
        if not path:
            return
        doc = SimpleDocTemplate(path, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        story = [
            Paragraph("LAPORAN MANAJEMEN ANTRIAN", styles["Title"]),
            Paragraph(f"Dicetak: {datetime.now().strftime('%d-%m-%Y %H:%M')}", styles["Normal"]),
            Spacer(1, 15)
        ]
        table_data = [["No", "Nomor", "Tanggal", "Nama", "Keperluan", "Status"]]
        for i, r in enumerate(rows, 1):
            table_data.append([str(i), f"A{r['nomor']:03d}", str(r["tanggal"]),
                               r["nama"], r["keperluan"], r["status"]])
        table = Table(table_data, repeatRows=1,
                      colWidths=[35, 65, 85, 145, 210, 80])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1E3A8A")),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
            ("GRID", (0,0), (-1,-1), .4, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#EFF6FF")]),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ("FONTSIZE", (0,0), (-1,-1), 8),
            ("BOTTOMPADDING", (0,0), (-1,-1), 7),
            ("TOPPADDING", (0,0), (-1,-1), 7)
        ]))
        story.append(table)
        doc.build(story)
        messagebox.showinfo("Berhasil", f"PDF berhasil disimpan:\n{path}")

    def backup(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("Backup JSON", "*.json")],
            initialfile=f"backup_antrian_{date.today()}.json")
        if not path:
            return
        backup_data = {}
        for table in ("loket", "petugas", "data_antrian"):
            backup_data[table] = db_rows(f"SELECT * FROM {table}")
            for row in backup_data[table]:
                for key, value in row.items():
                    if isinstance(value, (date, datetime)):
                        row[key] = value.isoformat(sep=" ") if isinstance(value, datetime) else value.isoformat()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(backup_data, f, ensure_ascii=False, indent=2)
        messagebox.showinfo("Backup berhasil", f"Cadangan tersimpan:\n{path}")

    def restore(self):
        path = filedialog.askopenfilename(filetypes=[("Backup JSON", "*.json")])
        if not path:
            return
        if not messagebox.askyesno(
            "Konfirmasi Restore",
            "Restore akan mengganti data tabel loket, petugas, dan antrian saat ini.\n"
            "Sebaiknya buat backup terbaru sebelum melanjutkan.\n\nLanjutkan?"
        ):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            required = {"loket", "petugas", "data_antrian"}
            if not required.issubset(data):
                raise ValueError("File backup tidak memiliki struktur yang sesuai.")
            db = koneksi()
            cur = db.cursor()
            cur.execute("SET FOREIGN_KEY_CHECKS=0")
            for table in ("data_antrian", "petugas", "loket"):
                cur.execute(f"DELETE FROM {table}")
            for table in ("loket", "petugas", "data_antrian"):
                for row in data[table]:
                    columns = list(row.keys())
                    values = [row[c] for c in columns]
                    placeholders = ",".join(["%s"] * len(columns))
                    sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
                    cur.execute(sql, values)
            cur.execute("SET FOREIGN_KEY_CHECKS=1")
            db.commit()
            cur.close()
            db.close()
            messagebox.showinfo("Restore berhasil", "Data backup berhasil dipulihkan.")
            self.refresh_all()
        except Exception as e:
            messagebox.showerror("Restore gagal", str(e))

    def refresh_all(self):
        if hasattr(self, "tree") and self.tree.winfo_exists():
            self.load_tree(self.tree, self.get_today())
        self.show_dashboard()

    def logout(self):
        if messagebox.askyesno("Logout", "Keluar dari akun sekarang?"):
            for w in self.root.winfo_children():
                w.destroy()
            Login(self.root)


# ----------------------- RUN -----------------------

if __name__ == "__main__":
    try:
        setup_database()
        root = tk.Tk()
        Login(root)
        root.mainloop()
    except mysql.connector.Error as e:
        temp = tk.Tk()
        temp.withdraw()
        messagebox.showerror(
            "Koneksi MySQL gagal",
            "Pastikan MySQL XAMPP aktif dan konfigurasi database benar.\n\n" + str(e)
        )
        temp.destroy()
