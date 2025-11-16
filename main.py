# main.py
import tkinter as tk
from gui import RenPyBatchTranslator

if __name__ == "__main__":
    root = tk.Tk()
    app = RenPyBatchTranslator(root)
    root.mainloop()