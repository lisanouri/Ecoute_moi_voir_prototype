#!/tmp/proto_venv/bin/python

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json
import pyttsx3
import time


class DescriptionNode(Node):
    def __init__(self):
        super().__init__('description_node')

        # Init TTS
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 170)

        # Subscribe to YOLO detections
        self.subscription = self.create_subscription(
            String,
            '/vision/objects',
            self.callback_objects,
            10
        )

        # Anti-spam
        self.last_phrase = None
        self.last_time = 0
        self.min_interval = 2.0

        self.get_logger().info("Description node prêt, format 'detections' supporté.")

    def say(self, text):
        self.engine.say(text)
        self.engine.runAndWait()

    def compute_direction(self, bbox):
        """Déduit la direction approximative via le centre du bounding box."""
        center_x = (bbox["x1"] + bbox["x2"]) / 2

        if center_x < 100:
            return "à gauche"
        elif center_x > 200:
            return "à droite"
        else:
            return "devant"

    def callback_objects(self, msg):
        now = time.time()

        # Parse JSON
        try:
            data = json.loads(msg.data)
        except:
            return

        detections = data.get("detections", [])

        if not detections:
            self.get_logger().info("Aucun objet détecté")
            return

        # On prend la première détection
        det = detections[0]
        label = det.get("class", "objet")
        conf = det.get("confidence", 0)
        bbox = det.get("bbox", {"x1":150, "x2":170})

        if conf < 0.4:
            return

        direction = self.compute_direction(bbox)

        phrase = f"{label} {direction}"

        # anti-répétition
        if phrase == self.last_phrase and (now - self.last_time < self.min_interval):
            return

        self.last_phrase = phrase
        self.last_time = now

        self.get_logger().info(f"Annonce : {phrase}")
        self.say(phrase)


def main(args=None):
    rclpy.init(args=args)
    node = DescriptionNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
