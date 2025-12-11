#!/tmp/proto_venv/bin/python

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import requests
import numpy as np
import cv2
import time

class ESP32CamNode(Node):
    def __init__(self):
        super().__init__('esp32_cam_node')
        self.pub = self.create_publisher(Image, '/camera/image_raw', 10)
        self.bridge = CvBridge()
        self.url = "http://192.168.1.191:81/stream"
        self.timer = self.create_timer(1/5, self.timer_callback) 
        self.stream_bytes = b""
        self.get_logger().info(f"Node démarré, lecture du flux {self.url}")

    def timer_callback(self):
        try:
            r = requests.get(self.url, stream=True, timeout=5)
            for chunk in r.iter_content(chunk_size=1024):
                self.stream_bytes += chunk
                a = self.stream_bytes.find(b'\xff\xd8')  # Début JPEG
                b = self.stream_bytes.find(b'\xff\xd9')  # Fin JPEG
                if a != -1 and b != -1:
                    jpg = self.stream_bytes[a:b+2]
                    self.stream_bytes = self.stream_bytes[b+2:]
                    frame = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                    if frame is not None:
                        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
                        self.pub.publish(msg)
                    else:
                        self.get_logger().warn("Frame décodée nulle")
                    break  # Publier une frame par timer
        except requests.exceptions.RequestException as e:
            self.get_logger().warn(f"Erreur flux ESP32-CAM: {e}")
        except Exception as e:
            self.get_logger().warn(f"Erreur inattendue: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = ESP32CamNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()

