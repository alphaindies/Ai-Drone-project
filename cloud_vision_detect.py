import os, time, cv2
from google.cloud import vision

# set credentials
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "key.json"

# your mobile camera stream URL
STREAM_URL = "http://10.250.62.103:8080/video"  # change if your IP differs
CALL_INTERVAL = 1.0  # seconds between API calls

client = vision.ImageAnnotatorClient()

def detect_objects(frame):
    # encode to JPEG
    ret, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ret:
        return []
    image = vision.Image(content=buf.tobytes())
    response = client.object_localization(image=image)
    if response.error.message:
        print("Vision API error:", response.error.message)
        return []
    return response.localized_object_annotations

cap = cv2.VideoCapture(STREAM_URL)
if not cap.isOpened():
    raise SystemExit("Could not open camera stream. Check IP or Wi-Fi.")

last_call = 0
last_objects = []

while True:
    ret, frame = cap.read()
    if not ret:
        print("Failed to capture frame. Retrying...")
        time.sleep(0.2)
        continue

    now = time.time()
    if now - last_call > CALL_INTERVAL:
        last_objects = detect_objects(frame)
        last_call = now

    h, w, _ = frame.shape
    for obj in last_objects:
        name = obj.name
        score = obj.score
        verts = obj.bounding_poly.normalized_vertices
        xs = [int(v.x * w) for v in verts]
        ys = [int(v.y * h) for v in verts]
        x1, y1 = min(xs), min(ys)
        x2, y2 = max(xs), max(ys)
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, f"{name} {score*100:.1f}%", (x1, max(20, y1-10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    cv2.imshow("Cloud Vision Object Detection (Live)", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
