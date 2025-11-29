import os, cv2
from google.cloud import vision

# --- use your key file ---
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "key.json"

# create the Vision API client
client = vision.ImageAnnotatorClient()

# connect to your Android IP webcam stream
url = "http://192.0.0.4:8080/video"   # change the IP if yours is different
cap = cv2.VideoCapture(url)
ok, frame = cap.read()
cap.release()

if not ok:
    raise SystemExit("Couldn't read a frame. Check the phone IP or Wi-Fi.")

# encode the frame as JPEG bytes
ret, buf = cv2.imencode(".jpg", frame)
if not ret:
    raise SystemExit("JPEG encode failed.")

image = vision.Image(content=buf.tobytes())

# call Cloud Vision for object localization
resp = client.object_localization(image=image)
if resp.error.message:
    raise SystemExit(f"Vision API error: {resp.error.message}")

print(f"Found {len(resp.localized_object_annotations)} objects:")
for obj in resp.localized_object_annotations:
    print(f"- {obj.name} {obj.score*100:.1f}%")
