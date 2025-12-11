#!/tmp/proto_venv/bin/python

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge, CvBridgeError

import time
import json
import numpy as np
import cv2
from threading import Lock
from ultralytics import YOLO

from .class_translate_fr import CLASS_TRANSLATION_FR

class ObjectDetectionNode(Node):
    def __init__(self):
        super().__init__('object_detection_node')

        # Params
        self.declare_parameter('model', 'yolov8n.pt')  
        self.declare_parameter('conf_threshold', 0.25)
        self.declare_parameter('max_fps', 5.0)         
        self.declare_parameter('imgsz', 640)

        model_path = self.get_parameter('model').get_parameter_value().string_value
        self.conf_thres = float(self.get_parameter('conf_threshold').get_parameter_value().double_value)
        self.max_fps = float(self.get_parameter('max_fps').get_parameter_value().double_value)
        self.imgsz = int(self.get_parameter('imgsz').get_parameter_value().integer_value)

        self.get_logger().info(f"Chargement modèle YOLO : {model_path} (conf={self.conf_thres}, imgsz={self.imgsz})")
        self.model = YOLO(model_path)

        # Publishers / Subscriber
        self.bridge = CvBridge()
        self.pub_detections = self.create_publisher(String, '/vision/objects', 10)
        self.pub_annot = self.create_publisher(Image, '/camera/image_detected', 10)
        self.sub_image = self.create_subscription(Image, '/camera/image_raw', self.image_callback, 2)

        # Pour limiter l'inférence
        self._last_infer_time = 0.0
        self._min_interval = 1.0 / max(0.0001, self.max_fps)
        self._frame_lock = Lock()
        self._frame = None

        self.get_logger().info("Node de détection démarré. En attente d'images sur /camera/image_raw")

    def image_callback(self, msg: Image):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except CvBridgeError as e:
            self.get_logger().warn(f"Erreur CvBridge: {e}")
            return

        now = time.time()
        if (now - self._last_infer_time) < self._min_interval:
            return

        with self._frame_lock:
            self._frame = cv_image.copy()
            self._last_infer_time = now

        self.run_inference_and_publish()

    def run_inference_and_publish(self):
        with self._frame_lock:
            if self._frame is None:
                return
            frame = self._frame.copy()

        try:
            results = self.model(frame, imgsz=self.imgsz, conf=self.conf_thres, verbose=False)
        except Exception as e:
            self.get_logger().warn(f"Erreur modèle YOLO durant l'inference: {e}")
            return

        if len(results) == 0:
            detections = []
        else:
            r = results[0]
            boxes = getattr(r, 'boxes', None)
            detections = []
            if boxes is not None and len(boxes) > 0:
                try:
                    xyxy = boxes.xyxy.cpu().numpy()
                    confs = boxes.conf.cpu().numpy()
                    cls_ids = boxes.cls.cpu().numpy().astype(int)
                except Exception:
                    xyxy = np.array(boxes.xyxy)
                    confs = np.array(boxes.conf)
                    cls_ids = np.array(boxes.cls).astype(int)

                for i in range(len(xyxy)):
                    x1, y1, x2, y2 = [float(v) for v in xyxy[i]]
                    w = x2 - x1
                    h = y2 - y1
                    cls_id = int(cls_ids[i])
                    conf = float(confs[i])

                    # Filtrage par confiance >= 0.4
                    if conf < 0.4:
                        continue

                    cls_name = self.model.names.get(cls_id, str(cls_id))
                    cls_name = CLASS_TRANSLATION_FR.get(cls_name, cls_name)
                    detections.append({
                        'class': cls_name,
                        'class_id': cls_id,
                        'confidence': round(conf, 3),
                        'bbox': {
                            'x1': round(x1, 1),
                            'y1': round(y1, 1),
                            'x2': round(x2, 1),
                            'y2': round(y2, 1),
                            'w': round(w, 1),
                            'h': round(h, 1)
                        }
                    })

        # Publier résultats JSON
        msg = String()
        msg.data = json.dumps({'timestamp': time.time(), 'detections': detections}, ensure_ascii=False)
        self.pub_detections.publish(msg)

        # Annoter image et publier
        annotated = frame.copy()
        for d in detections:
            x1 = int(d['bbox']['x1'])
            y1 = int(d['bbox']['y1'])
            x2 = int(d['bbox']['x2'])
            y2 = int(d['bbox']['y2'])
            label = f"{d['class']} {d['confidence']:.2f}"

            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
            t_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
            cv2.rectangle(annotated, (x1, y1 - t_size[1] - 6), (x1 + t_size[0] + 6, y1), (0, 255, 0), -1)
            cv2.putText(annotated, label, (x1 + 3, y1 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

        try:
            out_msg = self.bridge.cv2_to_imgmsg(annotated, encoding='bgr8')
            self.pub_annot.publish(out_msg)
        except CvBridgeError as e:
            self.get_logger().warn(f"Erreur CvBridge publication image annotée: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = ObjectDetectionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Interruption clavier, arrêt.")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
