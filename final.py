import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
import joblib
import time
import threading
import csv
import os

# ===== GLOBAL =====
ser = None
model = None
collecting = False

# ===== GET PORTS =====
def get_ports():
    return [p.device for p in serial.tools.list_ports.comports()]

# ===== CONNECT =====
def connect_serial():
    global ser
    try:
        ser = serial.Serial(port_var.get(), 115200, timeout=2)
        time.sleep(2)
        status_label.config(text="Connected", fg="green")
    except:
        messagebox.showerror("Error", "Connection failed")

# ===== PARSE SENSOR DATA =====
def parse_line(line):
    try:
        parts = line.split()
        data = {}
        for p in parts:
            key, val = p.split(":")
            data[key] = float(val)

        return [
            data["BLUE"],
            data["RED"],
            data["IR"],
            data["GREEN"]
        ]
    except:
        return None

# ===== DATASET COLLECTION =====
def start_collection():
    global collecting

    hb = hb_entry.get()
    bil = bil_entry.get()

    if hb == "" or bil == "":
        messagebox.showwarning("Input Error", "Enter Hb & Bilirubin")
        return

    if ser is None:
        messagebox.showwarning("Error", "Connect COM first")
        return

    # Create file with header if not exists
    if not os.path.exists("dataset.csv"):
        with open("dataset.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Hb", "Bilirubin", "BLUE", "RED", "IR", "GREEN"])

    collecting = True
    threading.Thread(target=collect_data, args=(hb, bil), daemon=True).start()

def stop_collection():
    global collecting
    collecting = False
    data_display.insert(tk.END, "\n--- Stopped ---\n")

def collect_data(hb, bil):
    global collecting

    while collecting:
        try:
            ser.write(b'1\n')
            line = ser.readline().decode().strip()

            data_display.insert(tk.END, line + "\n")
            data_display.see(tk.END)

            values = parse_line(line)

            if values:
                with open("dataset.csv", 'a', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow([hb, bil] + values)

        except Exception as e:
            data_display.insert(tk.END, f"Error: {e}\n")

        time.sleep(2)

# ===== TRAIN MODEL =====
def train_model():
    global model
    try:
        df = pd.read_csv("dataset.csv")

        X = df[["BLUE", "RED", "IR", "GREEN"]]
        y = df[["Hb", "Bilirubin"]]

        model = RandomForestRegressor(n_estimators=100)
        model.fit(X, y)

        joblib.dump(model, "model.pkl")

        train_status.config(text="Model Trained ✔", fg="green")

    except Exception as e:
        messagebox.showerror("Error", str(e))

# ===== PREDICT =====
def predict():
    global model

    if ser is None:
        messagebox.showwarning("Error", "Connect COM first")
        return

    try:
        model = joblib.load("model.pkl")
    except:
        messagebox.showwarning("Error", "Train model first")
        return

    def run():
        try:
            ser.write(b'1\n')
            line = ser.readline().decode().strip()

            raw_label.config(text=f"Raw: {line}")

            values = parse_line(line)

            if not values:
                result_label.config(text="Invalid data", fg="red")
                return

            pred = model.predict([values])[0]

            hb_pred = round(pred[0], 2)
            bil_pred = round(pred[1], 2)

            result_label.config(
                text=f"Hb: {hb_pred} g/dL | Bilirubin: {bil_pred} mg/dL",
                fg="blue"
            )

            # Send back to ESP32
            ser.write(f"HB:{hb_pred} BR:{bil_pred}\n".encode())

        except Exception as e:
            result_label.config(text=f"Error: {e}", fg="red")

    threading.Thread(target=run, daemon=True).start()

# ===== UI =====
root = tk.Tk()
root.title("Hb & Bilirubin Prediction System")
root.geometry("820x480")

# LEFT PANEL
left = tk.Frame(root)
left.pack(side=tk.LEFT, padx=10, pady=10)

tk.Label(left, text="COM Port").pack(anchor='w')
port_var = tk.StringVar()
port_menu = ttk.Combobox(left, textvariable=port_var, values=get_ports())
port_menu.pack()

tk.Button(left, text="Refresh", command=lambda: port_menu.config(values=get_ports())).pack(pady=3)
tk.Button(left, text="Connect", command=connect_serial).pack(pady=3)

status_label = tk.Label(left, text="Not Connected", fg="red")
status_label.pack(pady=5)

# INPUTS
tk.Label(left, text="Hemoglobin (Hb)").pack(pady=5)
hb_entry = tk.Entry(left)
hb_entry.pack()

tk.Label(left, text="Bilirubin").pack(pady=5)
bil_entry = tk.Entry(left)
bil_entry.pack()

# DATASET BUTTONS
tk.Button(left, text="Start Dataset Collection", bg="green", fg="white", command=start_collection).pack(pady=5)
tk.Button(left, text="Stop", bg="red", fg="white", command=stop_collection).pack(pady=5)

# TRAIN
tk.Button(left, text="Train Model", bg="orange", command=train_model).pack(pady=10)
train_status = tk.Label(left, text="Model not trained", fg="red")
train_status.pack()

# PREDICT
tk.Button(left, text="Predict", bg="blue", fg="white", command=predict).pack(pady=20)

# RIGHT PANEL
right = tk.Frame(root)
right.pack(side=tk.RIGHT, padx=10, pady=10, fill=tk.BOTH, expand=True)

tk.Label(right, text="Live Data", font=("Arial", 12)).pack()

data_display = tk.Text(right, height=15)
data_display.pack(fill=tk.BOTH, expand=True)

raw_label = tk.Label(right, text="Raw: ---")
raw_label.pack(pady=5)

tk.Label(right, text="Prediction", font=("Arial", 12)).pack()

result_label = tk.Label(right, text="Hb: --- | Bilirubin: ---", font=("Arial", 14))
result_label.pack(pady=10)

# RUN
root.mainloop()
