import os
import sqlite3
from datetime import datetime
from flask import Flask, jsonify, redirect, render_template, request, url_for
from flask import send_from_directory

app = Flask(__name__)
DB_NAME = "database.db"

def data_hora_br():
    agora = datetime.now()
    # Formato brasileiro: 30/11/2026 - 21:58
    texto_br = agora.strftime("%d/%m/%Y - %H:%M")
    # Formato para salvar no banco: 2026-11-30 21:58:00
    banco_br = agora.strftime("%Y-%m-%d %H:%M:%S")
    return texto_br, banco_br


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Tabela de Categorias
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)

    # Tabela de Itens de Estoque
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            quantity INTEGER NOT NULL DEFAULT 0,
            price REAL NOT NULL DEFAULT 0.0
        )
    """)

    # Tabela de Vendas (para contabilizar no card do topo)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER,
            quantity INTEGER,
            total REAL,
            sale_date TEXT
        )
    """)

    # Inserir dados iniciais caso o banco esteja vazio
    cursor.execute("SELECT COUNT(*) FROM items")
    if cursor.fetchone()[0] == 0:
        categorias = [
            "Bicicletas",
            "Peças e Componentes",
            "Pneus e Câmaras",
            "Acessórios",
            "Vestuário e Proteção",
            "Ferramentas e Manutenção",
            "Lubrificantes",
        ]
        for cat in categorias:
            cursor.execute(
                "INSERT OR IGNORE INTO categories (name) VALUES (?)", (cat,)
            )

        itens_iniciais = [
            (
                "Câmara de Ar Aro 29",
                "Pneus e Câmaras",
                "Bico fino (Presta) 48mm",
                25,
                28.00,
            ),
            (
                "Pneu MTB 29x2.10",
                "Pneus e Câmaras",
                "Cravo baixo para terra e asfalto",
                12,
                89.90,
            ),
            (
                "Corrente 9 Velocidades",
                "Peças e Componentes",
                "Aço reforçado 116 elos",
                18,
                65.00,
            ),
            (
                "Capacete Ciclismo Adulto",
                "Vestuário e Proteção",
                "Com regulagem e luz traseira LED",
                10,
                120.00,
            ),
            (
                "Óleo Lubrificante Cera 120ml",
                "Lubrificantes",
                "Para corrente tempo seco",
                30,
                24.50,
            ),
        ]
        cursor.executemany(
            """
            INSERT INTO items (name, category, description, quantity, price)
            VALUES (?, ?, ?, ?, ?)
        """,
            itens_iniciais,
        )

        # Simula 12 vendas registradas
        _, data_banco = data_hora_br()
        for i in range(12):
            cursor.execute(
                "INSERT INTO sales (item_id, quantity, total, sale_date) VALUES (1, 1, 38.00, ?)",
                (data_banco,),
            )

    conn.commit()
    conn.close()

@app.route("/imagem-topo")
def imagem_topo():
  return send_from_directory("templates", "bike.png")

@app.route("/")
def index():
    conn = get_db_connection()
    items = conn.execute("SELECT * FROM items ORDER BY id ASC").fetchall()
    categories = conn.execute(
        "SELECT * FROM categories ORDER BY name ASC"
    ).fetchall()

    total_items = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    total_sales = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    total_categories = conn.execute(
        "SELECT COUNT(*) FROM categories"
    ).fetchone()[0]
    total_users = 3

    conn.close()

    data_atual, _ = data_hora_br()
    return render_template(
        "index.html",
        items=items,
        categories=categories,
        total_items=total_items,
        total_sales=total_sales,
        total_categories=total_categories,
        total_users=total_users,
        data_atual=data_atual,
    )


@app.route("/add_item", methods=["POST"])
def add_item():
    name = request.form["name"]
    category = request.form["category"]
    description = request.form["description"]
    quantity = int(request.form["quantity"])
    price = float(request.form["price"])

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO items (name, category, description, quantity, price) VALUES (?, ?, ?, ?, ?)",
        (name, category, description, quantity, price),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/stock_entry/<int:item_id>", methods=["POST"])
def stock_entry(item_id):
    add_qty = int(request.form["add_quantity"])
    conn = get_db_connection()
    conn.execute(
        "UPDATE items SET quantity = quantity + ? WHERE id = ?",
        (add_qty, item_id),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/update_item/<int:item_id>", methods=["POST"])
def update_item(item_id):
    name = request.form["name"]
    category = request.form["category"]
    description = request.form["description"]
    quantity = int(request.form["quantity"])
    price = float(request.form["price"])

    conn = get_db_connection()
    conn.execute(
        """
        UPDATE items
        SET name = ?, category = ?, description = ?, quantity = ?, price = ?
        WHERE id = ?
    """,
        (name, category, description, quantity, price, item_id),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/delete_item/<int:item_id>", methods=["POST"])
def delete_item(item_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))