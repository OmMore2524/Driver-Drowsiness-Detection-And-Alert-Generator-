
################################################  below is detect mobile ###################


import cv2
import mediapipe as mp
import numpy as np
from playsound import playsound
import threading
import time
from ultralytics import YOLO

# Alert state tracking
last_alert_time = {}
ALERT_COOLDOWN = 2.0  # seconds between same alert type

# Eye landmarks
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

# Mouth landmarks for MAR
MOUTH = [13, 14, 78, 308, 82, 312]
HEAD_POINTS = [234, 454]

# EAR calculation
def calculate_ear(eye_points):
    A = np.linalg.norm(eye_points[1] - eye_points[5])
    B = np.linalg.norm(eye_points[2] - eye_points[4])
    C = np.linalg.norm(eye_points[0] - eye_points[3])
    return (A + B) / (2.0 * C)

# MAR calculation
def calculate_mar(m):
    A = np.linalg.norm(m[1] - m[0])   # upper-lower lip
    B = np.linalg.norm(m[3] - m[2])   # left to right
    C = np.linalg.norm(m[5] - m[4])   # left to right inner
    return (A) / ((B + C) / 2)

def calculate_head_tilt(p1, p2):
    # vertical difference
    dy = abs(p1[1] - p2[1])
    dx = abs(p1[0] - p2[0])
    # angle in degrees
    angle = np.degrees(np.arctan2(dy, dx))
    return angle

# ---- ALERT SOUND FUNCTIONS ----
def safe_sound(path):
    try:
        threading.Thread(target=lambda: playsound(path), daemon=True).start()
    except:
        print(f"Could not play sound: {path}")

def play_drowsy():
    safe_sound("static/alarm_sound.wav")

def play_yawn():
    safe_sound("static/yawn_alert1.mp3")

def play_tilt():
    safe_sound("static/head_alert1.wav")

# ---- MAIN ----
def generate_frames():
    try:
        # Initialize Mediapipe
        mp_face = mp.solutions.face_mesh
        face_mesh = mp_face.FaceMesh(max_num_faces=1)
        print("Mediapipe initialized successfully")
    except Exception as e:
        print(f"Mediapipe initialization failed: {e}")
        face_mesh = None
    
    try:
        # Initialize YOLO model
        model = YOLO("yolov8n.pt")     # Mobile detection model
        print("YOLO model loaded successfully")
    except Exception as e:
        print(f"YOLO model loading failed: {e}")
        model = None
    
    # Try to open camera
    cap = None
    for camera_index in [0, 1, 2]:  # Try different camera indices
        cap = cv2.VideoCapture(camera_index)
        if cap.isOpened():
            print(f"Camera {camera_index} opened successfully")
            break
        else:
            print(f"Camera {camera_index} failed to open")
            cap.release()
    
    if not cap or not cap.isOpened():
        print("No camera available, using fallback frame")
        # Create fallback generator
        while True:
            # Create a placeholder frame
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "NO CAMERA DETECTED", (100, 220), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            cv2.putText(frame, "Please check your camera connection", (50, 260),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.1)
        return

    # Parameters
    EAR_THRESHOLD = 0.20
    EAR_FRAME_LIMIT = 15
    MAR_THRESHOLD = 0.62
    MAR_FRAME_LIMIT = 4
    TILT_THRESHOLD = 22
    TILT_FRAME_LIMIT = 5
    
    ear_count = 0
    mar_count = 0
    tilt_count = 0
    
    print("Starting video stream...")
    
    while True:
        try:
            # Read frame
            ret, frame = cap.read()
            if not ret:
                print("Failed to grab frame, trying to reconnect...")
                # Try to reconnect
                cap.release()
                time.sleep(1)
                cap = cv2.VideoCapture(0)
                if not cap.isOpened():
                    # Create error frame
                    frame = np.zeros((480, 640, 3), dtype=np.uint8)
                    cv2.putText(frame, "CAMERA ERROR", (150, 240),
                               cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                else:
                    continue  # Skip this iteration and try again
            
            # Get frame dimensions
            h, w = frame.shape[:2]
            
            # Convert to RGB for face mesh
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Process with Mediapipe if available
            if face_mesh:
                results_face = face_mesh.process(rgb)
            else:
                results_face = None
            
            phone_detected = False
            
            # ---------------- YOLO Mobile Detection ----------------
            if model:
                try:
                    results_yolo = model(frame, stream=True, classes=[67])  # ONLY phone class
                    for r in results_yolo:
                        for box in r.boxes:
                            conf = float(box.conf[0])
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            area = (x2 - x1) * (y2 - y1)
                            if conf > 0.35 and area > 2000:
                                phone_detected = True
                                cv2.rectangle(frame, (x1, y1), (x2, y2), (0,165,255), 3)
                                cv2.putText(frame, "PHONE DETECTED", (x1, y1 - 10),
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,165,255), 2)
                except Exception as e:
                    print(f"YOLO detection error: {e}")
            
            # ---- MOBILE ALERT ----
            if phone_detected:
                cv2.putText(frame, "USING MOBILE !!", (160, 210),
                            cv2.FONT_HERSHEY_SIMPLEX, 2, (0,140,255), 3)
                current_time = time.time()
                if "mobile" not in last_alert_time or (current_time - last_alert_time["mobile"]) > ALERT_COOLDOWN:
                    safe_sound("static/mobile_alert.mp3")
                    last_alert_time["mobile"] = current_time
            
            # ---------------- FACE LANDMARKS ----------------
            if results_face and results_face.multi_face_landmarks:
                for fl in results_face.multi_face_landmarks:
                    # EYES
                    left_eye = np.array([[int(fl.landmark[i].x * w),
                                          int(fl.landmark[i].y * h)] for i in LEFT_EYE])
                    right_eye = np.array([[int(fl.landmark[i].x * w),
                                           int(fl.landmark[i].y * h)] for i in RIGHT_EYE])
                    
                    ear = (calculate_ear(left_eye) + calculate_ear(right_eye)) / 2
                    cv2.putText(frame, f"EAR: {ear:.2f}", (30, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 2)
                    
                    if ear < EAR_THRESHOLD:
                        ear_count += 1
                    else:
                        ear_count = 0
                    
                    # MOUTH
                    mouth = np.array([[int(fl.landmark[i].x * w),
                                       int(fl.landmark[i].y * h)] for i in MOUTH])
                    
                    mar = calculate_mar(mouth)
                    cv2.putText(frame, f"MAR: {mar:.2f}", (30, 90),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)
                    
                    if mar > MAR_THRESHOLD:
                        mar_count += 1
                    else:
                        mar_count = 0
                    
                    # HEAD TILT
                    head_p1 = np.array([int(fl.landmark[HEAD_POINTS[0]].x * w),
                                        int(fl.landmark[HEAD_POINTS[0]].y * h)])
                    head_p2 = np.array([int(fl.landmark[HEAD_POINTS[1]].x * w),
                                        int(fl.landmark[HEAD_POINTS[1]].y * h)])
                    
                    tilt_angle = calculate_head_tilt(head_p1, head_p2)
                    cv2.putText(frame, f"TILT: {tilt_angle:.1f}°", (30, 130),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (255,0,255), 2)
                    
                    if tilt_angle > TILT_THRESHOLD:
                        tilt_count += 1
                    else:
                        tilt_count = 0
            
            # ---- ALERT LOGIC ----
            current_time = time.time()
            
            # YAWN ALERT
            if mar_count > MAR_FRAME_LIMIT:
                cv2.putText(frame, "YAWN DETECTED !!", (180, 140),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0,165,255), 2)
                if "yawn" not in last_alert_time or (current_time - last_alert_time["yawn"]) > ALERT_COOLDOWN:
                    play_yawn()
                    last_alert_time["yawn"] = current_time
            
            # DROWSY ALERT
            if ear_count > EAR_FRAME_LIMIT:
                cv2.putText(frame, "DROWSY !!", (200, 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 2, (0,0,255), 3)
                if "drowsy" not in last_alert_time or (current_time - last_alert_time["drowsy"]) > ALERT_COOLDOWN:
                    play_drowsy()
                    last_alert_time["drowsy"] = current_time
            
            # HEAD TILT ALERT
            if tilt_count > TILT_FRAME_LIMIT:
                cv2.putText(frame, "HEAD TILT !!", (180, 200),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0,140,255), 2)
                if "tilt" not in last_alert_time or (current_time - last_alert_time["tilt"]) > ALERT_COOLDOWN:
                    play_tilt()
                    last_alert_time["tilt"] = current_time
            
            # Encode and yield frame
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            else:
                # Create fallback frame if encoding fails
                error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(error_frame, "FRAME ENCODING ERROR", (100, 240),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                ret, buffer = cv2.imencode('.jpg', error_frame)
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
        except Exception as e:
            print(f"Error in frame processing: {e}")
            # Create error frame
            error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(error_frame, f"ERROR: {str(e)[:30]}", (100, 240),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            ret, buffer = cv2.imencode('.jpg', error_frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.1)  # Prevent tight loop on error
    
    # Cleanup (this will never be reached in the current structure)
    if cap:
        cap.release()
