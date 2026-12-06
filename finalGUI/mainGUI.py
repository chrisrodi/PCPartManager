# A PC part manager (GUI version).
# Uses the same SQLite database as the console version.
import os
import sqlite3
import math
import tkinter as tk
from tkinter import messagebox
import pyttsx3

engine = pyttsx3.init()
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_NAME = os.path.join(PROJECT_DIR, 'partDatabase.db')

# ---- SQL storage ----
def getConnection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute('''CREATE TABLE IF NOT EXISTS parts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL, name TEXT NOT NULL,
        cost REAL NOT NULL, quantity INTEGER NOT NULL)''')
    return conn

def speak(words):
    engine.say(words)
    engine.runAndWait()

def insertPart(category, name, cost, quantity):
    with getConnection() as conn:
        cursor = conn.execute('INSERT INTO parts (category, name, cost, quantity) VALUES (?, ?, ?, ?)', (category, name, cost, quantity))
        part_id = cursor.lastrowid
    conn.close()
    return part_id

def readParts():
    with getConnection() as conn:
        rows = conn.execute('SELECT id, category, name, cost, quantity FROM parts ORDER BY id').fetchall()
    conn.close()
    return [list(row) for row in rows]

def updatePart(part_id, category, name, cost, quantity):
    with getConnection() as conn:
        conn.execute('UPDATE parts SET category = ?, name = ?, cost = ?, quantity = ? WHERE id = ?', (category, name, cost, quantity, part_id))
    conn.close()

def deletePart(part_id):
    with getConnection() as conn:
        conn.execute('DELETE FROM parts WHERE id = ?', (part_id,))
    conn.close()

# ---- Window and shared data ----
window = tk.Tk()
window.title('PC Part Manager')
window.geometry('720x420')
my_pc_parts = readParts()
selected_index = None
category_text = tk.StringVar()
name_text = tk.StringVar()
cost_text = tk.StringVar()
quantity_text = tk.StringVar()

# ---- Helpers ----
def getFormValues():
    category = category_text.get().strip()
    name = name_text.get().strip()
    if not category or not name:
        messagebox.showerror('Error', 'Category and name cannot be blank.')
        return None
    try:
        cost = float(cost_text.get().strip().lstrip('$'))
    except ValueError:
        cost = -1
    if not math.isfinite(cost) or cost < 0:
        messagebox.showerror('Error', 'Cost must be a non-negative number.')
        return None
    try:
        quantity = int(quantity_text.get().strip())
    except ValueError:
        quantity = -1
    if quantity < 0 or quantity > 2**63-1:
        messagebox.showerror('Error', 'Quantity must be a valid non-negative whole number.')
        return None
    return category, name, cost, quantity

def clearForm():
    global selected_index
    selected_index = None
    category_text.set('')
    name_text.set('')
    cost_text.set('')
    quantity_text.set('')
    part_list.selection_clear(0, tk.END)

def getPartLines():
    lines = []
    for i, (part_id, category, name, cost, quantity) in enumerate(my_pc_parts, 1):
        lines.append(f'{i}. [{category}] {name} | Cost: ${cost:.2f} | Qty: {quantity}')
    return lines

def refreshPartList():
    # Rebuild the listbox after a database change.
    part_list.delete(0, tk.END)
    for line in getPartLines():
        part_list.insert(tk.END, line)
    if selected_index is not None:
        part_list.selection_set(selected_index)

# ---- Button functions ----
def selectPart(index):
    global selected_index
    selected_index = index
    part_id, category, name, cost, quantity = my_pc_parts[index]
    category_text.set(category)
    name_text.set(name)
    cost_text.set(f'{cost:.2f}')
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
    speak(f'{name} was added')

def updateButton():
    if selected_index is None:
        messagebox.showerror('Error', 'Select a part to update.')
        return
    values = getFormValues()
    if values is None:
        return
    category, name, cost, quantity = values
    part_id = my_pc_parts[selected_index][0]
    updatePart(part_id, category, name, cost, quantity)
    my_pc_parts[selected_index] = [part_id, category, name, cost, quantity]
    refreshPartList()
    speak(f'{name} was updated')

def removeButton():
    if selected_index is None:
        messagebox.showerror('Error', 'Select a part to remove.')
        return
    my_part = my_pc_parts[selected_index]
    deletePart(my_part[0])
    my_pc_parts.pop(selected_index)
    clearForm()
    refreshPartList()
    speak(f'{my_part[2]} was removed')

def listButton():
    global my_pc_parts
    my_pc_parts = readParts()
    clearForm()
    refreshPartList()
    speak('Listing all Parts')

def exitButton():
    speak('GoodBye!')
    window.destroy()

# ---- UI DESIGN HERE ----
# Basic labels and text boxes.
form = tk.Frame(window)
form.pack(fill='x', padx=15, pady=10)
form.columnconfigure(1, weight=1)
for row, (label, variable) in enumerate([
    ('Category:', category_text), ('Component Name:', name_text),
    ('Cost:', cost_text), ('Quantity:', quantity_text)
]):
    tk.Label(form, text=label).grid(row=row, column=0, sticky='w', padx=5, pady=4)
    tk.Entry(form, textvariable=variable).grid(row=row, column=1, sticky='ew', padx=5, pady=4)

# Buttons connected to the existing functions.
buttons = tk.Frame(window)
buttons.pack(pady=5)
for label, command in [('Add', addButton), ('Update', updateButton),
                       ('Remove', removeButton), ('List', listButton), ('Clear', clearForm)]:
    tk.Button(buttons, text=label, command=command, width=10).pack(side='left', padx=4)

# Listbox with a scrollbar.
list_frame = tk.Frame(window)
list_frame.pack(fill='both', expand=True, padx=15, pady=10)
scrollbar = tk.Scrollbar(list_frame)
scrollbar.pack(side='right', fill='y')
part_list = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, exportselection=False)
part_list.pack(side='left', fill='both', expand=True)
scrollbar.config(command=part_list.yview)

def onPartSelected(event):
    selection = part_list.curselection()
    if selection:
        selectPart(selection[0])

part_list.bind('<<ListboxSelect>>', onPartSelected)
tk.Button(window, text='Exit', command=exitButton, width=10).pack(pady=(0, 10))

def main():
    refreshPartList()
    window.protocol('WM_DELETE_WINDOW', exitButton)
    window.after(300, lambda: speak('PC Part Manager'))
    window.mainloop()

if __name__ == '__main__':
    main()
