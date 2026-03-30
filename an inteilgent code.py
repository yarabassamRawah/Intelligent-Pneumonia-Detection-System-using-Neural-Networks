import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
import time
import winsound

from ultralytics import YOLO
STOP_TIME_THRESHOLD = 3
SPEED_THRESHOLD = 2
PIXEL_TO_METER = 0.05
FPS = 30
STOP_TIME_THRESHOLD = 3
SPEED_THRESHOLD = 2
PIXEL_TO_METER = 0.05
FPS = 30

model = YOLO("yolov8n.pt")
class AccidentDetectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🚑 نظام ذكي لاكتشاف الحوادث")
        self.root.geometry("1000x650")

        self.video_path = None
        self.cap = None
        self.running = False

        self.positions = []
        self.last_move_time = time.time()
        self.alert_sent = False

        self.video_label = tk.Label(root)
        self.video_label.pack()

        self.info_label = tk.Label(root, font=("Arial", 14))
        self.info_label.pack()

        self.alert_label = tk.Label(root, text="", fg="red",
                                    font=("Arial", 20, "bold"))
        self.alert_label.pack()

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="📂 اختيار فيديو",
                  command=self.load_video).grid(row=0, column=0, padx=10)
        tk.Button(btn_frame, text="▶ تشغيل",
                  command=self.start).grid(row=0, column=1, padx=10)
        tk.Button(btn_frame, text="⏹ إيقاف",
                  command=self.stop).grid(row=0, column=2, padx=10)

    def load_video(self):
        self.video_path = filedialog.askopenfilename(
            filetypes=[("Video Files", "*.mp4 *.avi")]
        )

    def start(self):
        if not self.video_path:
            return
        self.cap = cv2.VideoCapture(self.video_path)
        self.running = True
        self.positions.clear()
        self.alert_sent = False
        self.last_move_time = time.time()
        self.process()

    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.alert_label.config(text="")
        self.info_label.config(text="")

    def calculate_speed(self):
        if len(self.positions) < 2:
            return 0
        (x1, y1), (x2, y2) = self.positions[-2], self.positions[-1]
        dist_pixels = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        dist_meters = dist_pixels * PIXEL_TO_METER
        return dist_meters * FPS

    def process(self):
        if not self.running:
            return

        ret, frame = self.cap.read()
        if not ret:
            self.stop()
            return

        frame = cv2.resize(frame, (900, 500))
        h, w, _ = frame.shape

        results = model(frame, verbose=False)

        car_detected = False
        center = None

        for r in results:
            for box in r.boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])

                if model.names[cls] == "car" and conf > 0.5:
                    car_detected = True

                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2

                    cv2.rectangle(frame, (x1, y1), (x2, y2),
                                  (0, 255, 0), 2)

                    cv2.putText(frame, "Car", (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7, (0, 255, 0), 2)

                    center = (cx, cy)
                    self.positions.append(center)

                    if len(self.positions) > 10:
                        self.positions.pop(0)

        speed = self.calculate_speed()

        if speed > SPEED_THRESHOLD:
            self.last_move_time = time.time()
            self.alert_label.config(text="")
        else:
            if car_detected and time.time() - self.last_move_time > STOP_TIME_THRESHOLD:
                if not self.alert_sent:
                    self.alert_label.config(text="🚨 حادث مروري محتمل!")
                    winsound.Beep(1000, 700)
                    self.alert_sent = True

        self.info_label.config(
            text=f"🚗 سيارة: {'نعم' if car_detected else 'لا'} | "
                 f"📏 السرعة التقريبية: {speed:.2f} m/s"
        )

        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(img)
        imgtk = ImageTk.PhotoImage(img)

        self.video_label.imgtk = imgtk
        self.video_label.config(image=imgtk)

        self.root.after(30, self.process)

root = tk.Tk()
app = AccidentDetectionApp(root)
root.mainloop()