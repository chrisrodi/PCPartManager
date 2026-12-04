# A PC part manager (GUI version).
# Works the same way as finalConsole/mainConsole.py, but uses tkinter buttons
# instead of typed commands. Parts are saved to the same SQLite database.
#
# This file only has the button functionality. The UI design (windows,
# buttons, text boxes, list) gets added in the "UI DESIGN GOES HERE" section.

import pyttsx3
import os
import sqlite3
import tkinter as tk
from tkinter import messagebox

# Text-to-speech engine shared by the whole program
engine = pyttsx3.init()

# SQL database where the parts list is stored (same one the console uses)
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_NAME = os.path.join(PROJECT_DIR, "partDatabase.db")


# ---- SQL storage (uses the same database as console version for better continuity during A/B testing) ----
def getConnection():
    # Open the database and make sure the parts table exists
    conn = sqlite3.connect(DB_NAME)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS parts (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT    NOT NULL,
            name     TEXT    NOT NULL,
            cost     REAL    NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)
    return conn

def speak(words):
    engine.say(words)
    engine.runAndWait()

def insertPart(category, name, cost, quantity):
    # Add a new part to the database and return its id
    with getConnection() as conn:
        cursor = conn.execute(
            "INSERT INTO parts (category, name, cost, quantity) VALUES (?, ?, ?, ?)",
            (category, name, cost, quantity),
        )
        part_id = cursor.lastrowid
    conn.close()
    return part_id

def readParts():
    # Load every saved part. Each row is [id, category, name, cost, quantity]
    with getConnection() as conn:
        rows = conn.execute(
            "SELECT id, category, name, cost, quantity FROM parts ORDER BY id"
        ).fetchall()
    conn.close()
    return [list(row) for row in rows]

def updatePart(part_id, category, name, cost, quantity):
    # Overwrite an existing part in the database
    with getConnection() as conn:
        conn.execute(
            "UPDATE parts SET category = ?, name = ?, cost = ?, quantity = ? WHERE id = ?",
            (category, name, cost, quantity, part_id),
        )
    conn.close()

def deletePart(part_id):
    # Remove a part from the database
    with getConnection() as conn:
        conn.execute("DELETE FROM parts WHERE id = ?", (part_id,))
    conn.close()


# ---- Window and shared data ----
window = tk.Tk()
window.title("PC Part Manager")

# All parts, loaded from the database
my_pc_parts = readParts()

# Position (0, 1, 2...) of the part the user clicked in the list, or None
selected_index = None

# Values typed into the text boxes. Connect each text box to one of these
# with textvariable=, e.g. tk.Entry(window, textvariable=category_text)
category_text = tk.StringVar()
name_text = tk.StringVar()
cost_text = tk.StringVar()
quantity_text = tk.StringVar()


# ---- Helpers ----
def getFormValues():
    # Read and check the text boxes.
    # Returns (category, name, cost, quantity), or None if something is wrong.
    category = category_text.get().strip()
    name = name_text.get().strip()

    if category == "" or name == "":
        messagebox.showerror("Error", "Category and name cannot be blank.")
        return None

    # Allow an optional leading "$" (e.g., "$199.99")
    try:
        cost = float(cost_text.get().strip().lstrip("$"))
    except ValueError:
        cost = -1
    if cost < 0 or cost == float("inf"):
        messagebox.showerror("Error", "Cost must be a non-negative number (e.g., 199 or 199.99).")
        return None

    try:
        quantity = int(quantity_text.get().strip())
    except ValueError:
        quantity = -1
    if quantity < 0:
        messagebox.showerror("Error", "Quantity must be a whole number of at least 0.")
        return None

    return category, name, cost, quantity

def clearForm():
    # Empty the text boxes and forget the selected part
    #made global so GUI can also see the selected index
    global selected_index
    selected_index = None
    category_text.set("")
    name_text.set("")
    cost_text.set("")
    quantity_text.set("")

def getPartLines():
    # Each part as one line of text, numbered like the console's list
    lines = []
    i = 1
    for part_id, category, name, cost, quantity in my_pc_parts:
        lines.append(f"{i}. [{category}] {name} | Cost: ${cost:.2f} | Qty: {quantity}")
        i = i + 1
    return lines

def refreshPartList():
    # Called after every change so the list on screen stays up to date.
    # Garsen you can fill in this function when the UI comes through :)
    pass


# ---- Button functions ----
def selectPart(index):
    # Call this when the user clicks a part in the list (index starts at 0).
    # Fills the text boxes with that part so it can be updated or removed.
    global selected_index
    #made it global so the GUI using tkinker can see the selected index.
    selected_index = index
    part_id, category, name, cost, quantity = my_pc_parts[index]
    category_text.set(category)
    name_text.set(name)
    cost_text.set(f"{cost:.2f}")
    quantity_text.set(str(quantity))

def addButton():
    values = getFormValues()
    if values is None:
        return
    category, name, cost, quantity = values

    part_id = insertPart(category, name, cost, quantity)
    my_pc_parts.append([part_id, category, name, cost, quantity])
    clearForm()
    refreshPartList()
    speak(f"{name} was added")

def updateButton():
    if selected_index is None:
        messagebox.showerror("Error", "Select a part to update.")
        return
    values = getFormValues()
    if values is None:
        return
    category, name, cost, quantity = values

    # Keep the same database id
    part_id = my_pc_parts[selected_index][0]
    updatePart(part_id, category, name, cost, quantity)
    my_pc_parts[selected_index] = [part_id, category, name, cost, quantity]
    refreshPartList()
    speak(f"{name} was updated")

def removeButton():
    if selected_index is None:
        messagebox.showerror("Error", "Select a part to remove.")
        return

    my_part = my_pc_parts.pop(selected_index)
    deletePart(my_part[0])
    clearForm()
    refreshPartList()
    speak(f"{my_part[2]} was removed")

def listButton():
    # Reload the parts from the database and show them
    global my_pc_parts
    my_pc_parts = readParts()
    clearForm()
    refreshPartList()
    speak("Listing all Parts")

def exitButton():
    speak("GoodBye!")
    window.destroy()


# ---- UI DESIGN HERE ----

#   tk.Button(window, text="Add", command=addButton).pack() that stuff


def main():
    refreshPartList()
    window.protocol("WM_DELETE_WINDOW", exitButton)
    # Added lambda so it calls pyttsx3 AFTER the window fully opens
    window.after(300, lambda: speak("PC Part Manager"))
    window.mainloop()


# Only start the program when this file is run directly (not when imported)
if __name__ == '__main__':
    main()
