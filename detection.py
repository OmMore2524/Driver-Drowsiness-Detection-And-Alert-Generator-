
# ################################################  below is detect mobile ###################


# import cv2
# import mediapipe as mp
# import numpy as np
# from playsound import playsound
# import threading
# import time
# from ultralytics import YOLO

# # Alert state tracking
# last_alert_time = {}
# ALERT_COOLDOWN = 2.0  # seconds between same alert type

# # Eye landmarks
# LEFT_EYE = [33, 160, 158, 133, 153, 144]
# RIGHT_EYE = [362, 385, 387, 263, 373, 380]

# # Mouth landmarks for MAR
# MOUTH = [13, 14, 78, 308, 82, 312]
# HEAD_POINTS = [234, 454]

# # EAR calculation
# def calculate_ear(eye_points):
#     A = np.linalg.norm(eye_points[1] - eye_points[5])
#     B = np.linalg.norm(eye_points[2] - eye_points[4])
#     C = np.linalg.norm(eye_points[0] - eye_points[3])
#     return (A + B) / (2.0 * C)

# # MAR calculation
# def calculate_mar(m):
#     A = np.linalg.norm(m[1] - m[0])   # upper-lower lip
#     B = np.linalg.norm(m[3] - m[2])   # left to right
#     C = np.linalg.norm(m[5] - m[4])   # left to right inner
#     return (A) / ((B + C) / 2)

# def calculate_head_tilt(p1, p2):
#     # vertical difference
#     dy = abs(p1[1] - p2[1])
#     dx = abs(p1[0] - p2[0])
#     # angle in degrees
#     angle = np.degrees(np.arctan2(dy, dx))
#     return angle

# # ---- ALERT SOUND FUNCTIONS ----
# def safe_sound(path):
#     try:
#         threading.Thread(target=lambda: playsound(path), daemon=True).start()
#     except:
#         print(f"Could not play sound: {path}")

# def play_drowsy():
#     safe_sound("static/alarm_sound.wav")

# def play_yawn():
#     safe_sound("static/yawn_alert1.mp3")

# def play_tilt():
#     safe_sound("static/head_alert1.wav")

# # ---- MAIN ----
# def generate_frames():
#     try:
#         # Initialize Mediapipe
#         mp_face = mp.solutions.face_mesh
#         face_mesh = mp_face.FaceMesh(max_num_faces=1)
#         print("Mediapipe initialized successfully")
#     except Exception as e:
#         print(f"Mediapipe initialization failed: {e}")
#         face_mesh = None
    
#     try:
#         # Initialize YOLO model
#         model = YOLO("yolov8n.pt")     # Mobile detection model
#         print("YOLO model loaded successfully")
#     except Exception as e:
#         print(f"YOLO model loading failed: {e}")
#         model = None
    
#     # Try to open camera
#     cap = None
#     for camera_index in [0, 1, 2]:  # Try different camera indices
#         cap = cv2.VideoCapture(camera_index)
#         if cap.isOpened():
#             print(f"Camera {camera_index} opened successfully")
#             break
#         else:
#             print(f"Camera {camera_index} failed to open")
#             cap.release()
    
#     if not cap or not cap.isOpened():
#         print("No camera available, using fallback frame")
#         # Create fallback generator
#         while True:
#             # Create a placeholder frame
#             frame = np.zeros((480, 640, 3), dtype=np.uint8)
#             cv2.putText(frame, "NO CAMERA DETECTED", (100, 220), 
#                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#             cv2.putText(frame, "Please check your camera connection", (50, 260),
#                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
#             ret, buffer = cv2.imencode('.jpg', frame)
#             if ret:
#                 frame_bytes = buffer.tobytes()
#                 yield (b'--frame\r\n'
#                        b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
#             time.sleep(0.1)
#         return

#     # Parameters
#     EAR_THRESHOLD = 0.20
#     EAR_FRAME_LIMIT = 15
#     MAR_THRESHOLD = 0.62
#     MAR_FRAME_LIMIT = 4
#     TILT_THRESHOLD = 22
#     TILT_FRAME_LIMIT = 5
    
#     ear_count = 0
#     mar_count = 0
#     tilt_count = 0
    
#     print("Starting video stream...")
    
#     while True:
#         try:
#             # Read frame
#             ret, frame = cap.read()
#             if not ret:
#                 print("Failed to grab frame, trying to reconnect...")
#                 # Try to reconnect
#                 cap.release()
#                 time.sleep(1)
#                 cap = cv2.VideoCapture(0)
#                 if not cap.isOpened():
#                     # Create error frame
#                     frame = np.zeros((480, 640, 3), dtype=np.uint8)
#                     cv2.putText(frame, "CAMERA ERROR", (150, 240),
#                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
#                 else:
#                     continue  # Skip this iteration and try again
            
#             # Get frame dimensions
#             h, w = frame.shape[:2]
            
#             # Convert to RGB for face mesh
#             rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
#             # Process with Mediapipe if available
#             if face_mesh:
#                 results_face = face_mesh.process(rgb)
#             else:
#                 results_face = None
            
#             phone_detected = False
            
#             # ---------------- YOLO Mobile Detection ----------------
#             if model:
#                 try:
#                     results_yolo = model(frame, stream=True, classes=[67])  # ONLY phone class
#                     for r in results_yolo:
#                         for box in r.boxes:
#                             conf = float(box.conf[0])
#                             x1, y1, x2, y2 = map(int, box.xyxy[0])
#                             area = (x2 - x1) * (y2 - y1)
#                             if conf > 0.35 and area > 2000:
#                                 phone_detected = True
#                                 cv2.rectangle(frame, (x1, y1), (x2, y2), (0,165,255), 3)
#                                 cv2.putText(frame, "PHONE DETECTED", (x1, y1 - 10),
#                                             cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,165,255), 2)
#                 except Exception as e:
#                     print(f"YOLO detection error: {e}")
            
#             # ---- MOBILE ALERT ----
#             if phone_detected:
#                 cv2.putText(frame, "USING MOBILE !!", (160, 210),
#                             cv2.FONT_HERSHEY_SIMPLEX, 2, (0,140,255), 3)
#                 current_time = time.time()
#                 if "mobile" not in last_alert_time or (current_time - last_alert_time["mobile"]) > ALERT_COOLDOWN:
#                     safe_sound("static/mobile_alert.mp3")
#                     last_alert_time["mobile"] = current_time
            
#             # ---------------- FACE LANDMARKS ----------------
#             if results_face and results_face.multi_face_landmarks:
#                 for fl in results_face.multi_face_landmarks:
#                     # EYES
#                     left_eye = np.array([[int(fl.landmark[i].x * w),
#                                           int(fl.landmark[i].y * h)] for i in LEFT_EYE])
#                     right_eye = np.array([[int(fl.landmark[i].x * w),
#                                            int(fl.landmark[i].y * h)] for i in RIGHT_EYE])
                    
#                     ear = (calculate_ear(left_eye) + calculate_ear(right_eye)) / 2
#                     cv2.putText(frame, f"EAR: {ear:.2f}", (30, 50),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 2)
                    
#                     if ear < EAR_THRESHOLD:
#                         ear_count += 1
#                     else:
#                         ear_count = 0
                    
#                     # MOUTH
#                     mouth = np.array([[int(fl.landmark[i].x * w),
#                                        int(fl.landmark[i].y * h)] for i in MOUTH])
                    
#                     mar = calculate_mar(mouth)
#                     cv2.putText(frame, f"MAR: {mar:.2f}", (30, 90),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)
                    
#                     if mar > MAR_THRESHOLD:
#                         mar_count += 1
#                     else:
#                         mar_count = 0
                    
#                     # HEAD TILT
#                     head_p1 = np.array([int(fl.landmark[HEAD_POINTS[0]].x * w),
#                                         int(fl.landmark[HEAD_POINTS[0]].y * h)])
#                     head_p2 = np.array([int(fl.landmark[HEAD_POINTS[1]].x * w),
#                                         int(fl.landmark[HEAD_POINTS[1]].y * h)])
                    
#                     tilt_angle = calculate_head_tilt(head_p1, head_p2)
#                     cv2.putText(frame, f"TILT: {tilt_angle:.1f}°", (30, 130),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 1, (255,0,255), 2)
                    
#                     if tilt_angle > TILT_THRESHOLD:
#                         tilt_count += 1
#                     else:
#                         tilt_count = 0
            
#             # ---- ALERT LOGIC ----
#             current_time = time.time()
            
#             # YAWN ALERT
#             if mar_count > MAR_FRAME_LIMIT:
#                 cv2.putText(frame, "YAWN DETECTED !!", (180, 140),
#                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0,165,255), 2)
#                 if "yawn" not in last_alert_time or (current_time - last_alert_time["yawn"]) > ALERT_COOLDOWN:
#                     play_yawn()
#                     last_alert_time["yawn"] = current_time
            
#             # DROWSY ALERT
#             if ear_count > EAR_FRAME_LIMIT:
#                 cv2.putText(frame, "DROWSY !!", (200, 80),
#                             cv2.FONT_HERSHEY_SIMPLEX, 2, (0,0,255), 3)
#                 if "drowsy" not in last_alert_time or (current_time - last_alert_time["drowsy"]) > ALERT_COOLDOWN:
#                     play_drowsy()
#                     last_alert_time["drowsy"] = current_time
            
#             # HEAD TILT ALERT
#             if tilt_count > TILT_FRAME_LIMIT:
#                 cv2.putText(frame, "HEAD TILT !!", (180, 200),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (0,140,255), 2)
#                 if "tilt" not in last_alert_time or (current_time - last_alert_time["tilt"]) > ALERT_COOLDOWN:
#                     play_tilt()
#                     last_alert_time["tilt"] = current_time
            
#             # Encode and yield frame
#             ret, buffer = cv2.imencode('.jpg', frame)
#             if ret:
#                 frame_bytes = buffer.tobytes()
#                 yield (b'--frame\r\n'
#                        b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
#             else:
#                 # Create fallback frame if encoding fails
#                 error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
#                 cv2.putText(error_frame, "FRAME ENCODING ERROR", (100, 240),
#                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
#                 ret, buffer = cv2.imencode('.jpg', error_frame)
#                 frame_bytes = buffer.tobytes()
#                 yield (b'--frame\r\n'
#                        b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
#         except Exception as e:
#             print(f"Error in frame processing: {e}")
#             # Create error frame
#             error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
#             cv2.putText(error_frame, f"ERROR: {str(e)[:30]}", (100, 240),
#                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
#             ret, buffer = cv2.imencode('.jpg', error_frame)
#             if ret:
#                 frame_bytes = buffer.tobytes()
#                 yield (b'--frame\r\n'
#                        b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
#             time.sleep(0.1)  # Prevent tight loop on error
    
#     # Cleanup (this will never be reached in the current structure)
#     if cap:
#         cap.release()




######################################### Below is detect yawning and close eyes ########################


import cv2
import mediapipe as mp
import numpy as np
import threading
import time
from ultralytics import YOLO
import pygame
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize pygame mixer
pygame.mixer.init()

# Initialize Mediapipe correctly
try:
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
    logger.info("✓ Mediapipe FaceMesh initialized")
except Exception as e:
    logger.error(f"✗ Mediapipe initialization failed: {e}")
    logger.error(f"Mediapipe version: {mp.__version__}")
    face_mesh = None

# Load YOLO model
try:
    model = YOLO("yolov8n.pt")
    logger.info("✓ YOLO model loaded")
except Exception as e:
    logger.error(f"✗ YOLO model loading failed: {e}")
    model = None

# Sound files
SOUND_FILES = {
    "drowsy": "static/alarm_sound.wav",
    "yawn": "static/yawn_alert1.mp3",
    "tilt": "static/head_alert1.wav",
    "mobile": "static/mobile_alert.mp3"
}

# Eye landmarks
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]
MOUTH = [13, 14, 78, 308, 82, 312]

# Sound function
def play_sound(sound_type):
    if sound_type in SOUND_FILES:
        try:
            sound_file = SOUND_FILES[sound_type]
            pygame.mixer.music.load(sound_file)
            pygame.mixer.music.play()
            logger.info(f"Playing {sound_type} sound")
        except Exception as e:
            logger.error(f"Error playing {sound_type}: {e}")

# EAR calculation
def calculate_ear(eye_points):
    A = np.linalg.norm(eye_points[1] - eye_points[5])
    B = np.linalg.norm(eye_points[2] - eye_points[4])
    C = np.linalg.norm(eye_points[0] - eye_points[3])
    return (A + B) / (2.0 * C)

# MAR calculation
def calculate_mar(mouth_points):
    A = np.linalg.norm(mouth_points[1] - mouth_points[0])
    B = np.linalg.norm(mouth_points[3] - mouth_points[2])
    C = np.linalg.norm(mouth_points[5] - mouth_points[4])
    return A / ((B + C) / 2)

def generate_frames():
    # Try different camera indices
    cap = None
    for idx in [0, 1, 2]:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            logger.info(f"✓ Camera opened on index {idx}")
            break
        cap.release()
        cap = None

    if cap is None:
        logger.error("✗ No camera detected on indices 0, 1, or 2")
        # Generate error frames so the user sees something in the browser
        while True:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "CAMERA NOT FOUND", (100, 220),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
            cv2.putText(frame, "Check permissions or connection", (80, 280),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            time.sleep(0.5)
        return
    
    # Set camera properties
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # Parameters
    EAR_THRESHOLD = 0.20
    MAR_THRESHOLD = 0.62
    
    ear_count = 0
    mar_count = 0
    
    while True:
        success, frame = cap.read()
        if not success:
            break
        
        # Flip for mirror effect
        frame = cv2.flip(frame, 1)
        
        # Convert to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Variables for display
        ear_value = 0
        mar_value = 0
        
        # Face detection
        if face_mesh:
            results = face_mesh.process(rgb_frame)
            
            if results.multi_face_landmarks:
                for face_landmarks in results.multi_face_landmarks:
                    h, w = frame.shape[:2]
                    
                    # Get eye landmarks
                    left_eye = []
                    right_eye = []
                    
                    for idx in LEFT_EYE:
                        x = int(face_landmarks.landmark[idx].x * w)
                        y = int(face_landmarks.landmark[idx].y * h)
                        left_eye.append([x, y])
                    
                    for idx in RIGHT_EYE:
                        x = int(face_landmarks.landmark[idx].x * w)
                        y = int(face_landmarks.landmark[idx].y * h)
                        right_eye.append([x, y])
                    
                    left_eye = np.array(left_eye)
                    right_eye = np.array(right_eye)
                    
                    # Calculate EAR
                    ear_left = calculate_ear(left_eye)
                    ear_right = calculate_ear(right_eye)
                    ear_value = (ear_left + ear_right) / 2
                    
                    # Get mouth landmarks
                    mouth = []
                    for idx in MOUTH:
                        x = int(face_landmarks.landmark[idx].x * w)
                        y = int(face_landmarks.landmark[idx].y * h)
                        mouth.append([x, y])
                    
                    mouth = np.array(mouth)
                    mar_value = calculate_mar(mouth)
        
        # Display values
        cv2.putText(frame, f"EAR: {ear_value:.2f}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.putText(frame, f"MAR: {mar_value:.2f}", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        # Drowsiness detection
        if ear_value < EAR_THRESHOLD:
            ear_count += 1
            if ear_count > 15:
                cv2.putText(frame, "DROWSY!", (200, 100),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                play_sound("drowsy")
                ear_count = 0  # Reset after alert
        else:
            ear_count = max(0, ear_count - 1)
        
        # Yawn detection
        if mar_value > MAR_THRESHOLD:
            mar_count += 1
            if mar_count > 5:
                cv2.putText(frame, "YAWNING!", (200, 150),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 165, 255), 3)
                play_sound("yawn")
                mar_count = 0  # Reset after alert
        else:
            mar_count = max(0, mar_count - 1)
        
        # Mobile phone detection
        if model:
            try:
                results = model(frame, classes=[67], verbose=False)
                for result in results:
                    if result.boxes is not None:
                        for box in result.boxes:
                            conf = float(box.conf[0])
                            if conf > 0.4:
                                x1, y1, x2, y2 = map(int, box.xyxy[0])
                                area = (x2 - x1) * (y2 - y1)
                                if area > 2000:
                                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 165, 255), 2)
                                    cv2.putText(frame, f"PHONE {conf:.2f}", (x1, y1-10),
                                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
                                    play_sound("mobile")
            except Exception as e:
                logger.error(f"YOLO error: {e}")
        
        # Encode frame
        ret, buffer = cv2.imencode('.jpg', frame)
        if ret:
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    cap.release()