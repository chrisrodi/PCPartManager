# A PC part manager (GUI version).
# Lets the user add, list, update, and remove PC parts in a window.
# Uses the same SQLite database as the console version, and the program
# reads key actions aloud using text-to-speech.

import pyttsx3
import os
import sqlite3
import tkinter as tk
from tkinter import messagebox

# Text-to-speech engine shared by the whole program
engine = pyttsx3.init()

# SQL database where the parts list is stored (shared with the console version).
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_NAME = os.path.join(PROJECT_DIR, "partDatabase.db")

# Largest whole number SQL can store in an INTEGER column (manually searched)
MAX_QUANTITY = 2**63 - 1

# ---- SQL storage ----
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
    # Use this to add speech to your methods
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
    # Load every saved part from the database as a list of rows.
    # Each row is [id, category, name, cost, quantity]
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
window.geometry("720x420")

# Parts loaded from the database; rows are [id, category, name, cost, quantity]
my_pc_parts = readParts()
# Position of the part picked in the list (None when nothing is picked)
selected_index = None

# Text box values
category_text = tk.StringVar()
name_text = tk.StringVar()
cost_text = tk.StringVar()
quantity_text = tk.StringVar()

# ---- Helpers ----
def getFormValues():
    # Read and check the text boxes; returns None if something is invalid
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
    # Also rejects infinity (and "nan", which fails every comparison)
    if not 0 <= cost < float("inf"):
        messagebox.showerror("Error", "Cost must be a non-negative number (e.g., 199 or 199.99).")
        return None

    try:
        quantity = int(quantity_text.get().strip())
    except ValueError:
        quantity = -1
    # Too big a number would crash when saving to the database
    if quantity < 0 or quantity > MAX_QUANTITY:
        messagebox.showerror("Error", "Quantity must be a whole number of at least 0.")
        return None

    return category, name, cost, quantity

def clearForm():
    # Empty the text boxes and unselect the part in the list
    global selected_index
    selected_index = None
    category_text.set("")
    name_text.set("")
    cost_text.set("")
    quantity_text.set("")
    part_list.selection_clear(0, tk.END)

def refreshPartList():
    # Rebuild the list on screen after a change, numbered like the console version
    part_list.delete(0, tk.END)
    i = 1
    for my_part in my_pc_parts:
        part_id, category, name, cost, quantity = my_part
        part_list.insert(tk.END, f"{i}. [{category}] {name} | Cost: ${cost:.2f} | Qty: {quantity}")
        i = i + 1
    if selected_index is not None:
        part_list.selection_set(selected_index)

def onPartSelected(event):
    # When a part is clicked in the list, fill the text boxes with its details
    global selected_index
    selection = part_list.curselection()
    if selection:
        selected_index = selection[0]
        part_id, category, name, cost, quantity = my_pc_parts[selected_index]
        category_text.set(category)
        name_text.set(name)
        cost_text.set(f"{cost:.2f}")
        quantity_text.set(str(quantity))

# ---- Button functions ----
def addButton():
    # Save the text box values as a new part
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
    # Replace the selected part with the text box values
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
    # Delete the selected part
    if selected_index is None:
        messagebox.showerror("Error", "Select a part to remove.")
        return
    my_part = my_pc_parts.pop(selected_index)
    deletePart(my_part[0])
    clearForm()
    refreshPartList()
    name = my_part[2]
    speak(f"{name} was removed")

def listButton():
    # Reload every part from the database
    global my_pc_parts
    my_pc_parts = readParts()
    clearForm()
    refreshPartList()
    speak("Listing all Parts")

def exitButton():
    speak("GoodBye!")
    window.destroy()

# ---- UI DESIGN HERE ----
# Labels and text boxes
form = tk.Frame(window)
form.pack(fill="x", padx=15, pady=10)
form.columnconfigure(1, weight=1)

tk.Label(form, text="Category:").grid(row=0, column=0, sticky="w", padx=5, pady=4)
tk.Entry(form, textvariable=category_text).grid(row=0, column=1, sticky="ew", padx=5, pady=4)

tk.Label(form, text="Component Name:").grid(row=1, column=0, sticky="w", padx=5, pady=4)
tk.Entry(form, textvariable=name_text).grid(row=1, column=1, sticky="ew", padx=5, pady=4)

tk.Label(form, text="Cost:").grid(row=2, column=0, sticky="w", padx=5, pady=4)
tk.Entry(form, textvariable=cost_text).grid(row=2, column=1, sticky="ew", padx=5, pady=4)

tk.Label(form, text="Quantity:").grid(row=3, column=0, sticky="w", padx=5, pady=4)
tk.Entry(form, textvariable=quantity_text).grid(row=3, column=1, sticky="ew", padx=5, pady=4)

# Buttons connected to the button functions
buttons = tk.Frame(window)
buttons.pack(pady=5)
tk.Button(buttons, text="Add", command=addButton, width=10).pack(side="left", padx=4)
tk.Button(buttons, text="Update", command=updateButton, width=10).pack(side="left", padx=4)
tk.Button(buttons, text="Remove", command=removeButton, width=10).pack(side="left", padx=4)
tk.Button(buttons, text="List", command=listButton, width=10).pack(side="left", padx=4)
tk.Button(buttons, text="Clear", command=clearForm, width=10).pack(side="left", padx=4)

# Parts list with a scrollbar
list_frame = tk.Frame(window)
list_frame.pack(fill="both", expand=True, padx=15, pady=10)
scrollbar = tk.Scrollbar(list_frame)
scrollbar.pack(side="right", fill="y")
part_list = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, exportselection=False)
part_list.pack(side="left", fill="both", expand=True)
scrollbar.config(command=part_list.yview)
part_list.bind("<<ListboxSelect>>", onPartSelected)

tk.Button(window, text="Exit", command=exitButton, width=10).pack(pady=(0, 10))

def main():
    # Show the saved parts, greet the user, and start the window
    refreshPartList()
    # Closing the window with the X works the same as the Exit button
    window.protocol("WM_DELETE_WINDOW", exitButton)
    window.after(300, lambda: speak("PC Part Manager"))
    window.mainloop()


# Only start the program when this file is run directly (not when imported)
if __name__ == "__main__":
    main()
