import threading
import time
from typing import Optional, Tuple

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import Image

from cv_bridge import CvBridge, CvBridgeError


class DualCameraViewer(Node):
    """Display ZED RGB and USB camera images side-by-side with a crosshair on USB feed."""

    def __init__(self) -> None:
        super().__init__('dual_camera_viewer')

        # Parameters
        self.declare_parameter('zed_topic', '/zed/zed_node/rgb_raw')
        self.declare_parameter('usb_topic', '/usb_camera/image_raw')
        self.declare_parameter('window_name', 'Dual Camera Viewer')
        self.declare_parameter('max_fps', 30.0)
        self.declare_parameter('resize_height', 480)
        # USB via OpenCV options
        self.declare_parameter('usb_use_opencv', False)
        self.declare_parameter('usb_device_index', 0)
        self.declare_parameter('usb_width', 640)
        self.declare_parameter('usb_height', 480)
        # Display options
        self.declare_parameter('zed_enabled', True)
        # Crosshair offset in centimeters (x: +right / -left, y: +down / -up)
        self.declare_parameter('crosshair_offset_x_cm', 0.0)
        self.declare_parameter('crosshair_offset_y_cm', 0.0)
        # Scaling from centimeters to pixels on the displayed (resized) image
        self.declare_parameter('pixels_per_cm', 10.0)

        self.zed_topic: str = self.get_parameter('zed_topic').get_parameter_value().string_value
        self.usb_topic: str = self.get_parameter('usb_topic').get_parameter_value().string_value
        self.window_name: str = self.get_parameter('window_name').get_parameter_value().string_value
        self.max_fps: float = float(self.get_parameter('max_fps').get_parameter_value().double_value)
        self.resize_height: int = int(self.get_parameter('resize_height').get_parameter_value().integer_value)
        self.usb_use_opencv: bool = bool(self.get_parameter('usb_use_opencv').get_parameter_value().bool_value)
        self.usb_device_index: int = int(self.get_parameter('usb_device_index').get_parameter_value().integer_value)
        self.usb_width: int = int(self.get_parameter('usb_width').get_parameter_value().integer_value)
        self.usb_height: int = int(self.get_parameter('usb_height').get_parameter_value().integer_value)
        self.zed_enabled: bool = bool(self.get_parameter('zed_enabled').get_parameter_value().bool_value)
        self.crosshair_offset_x_cm: float = float(self.get_parameter('crosshair_offset_x_cm').get_parameter_value().double_value)
        self.crosshair_offset_y_cm: float = float(self.get_parameter('crosshair_offset_y_cm').get_parameter_value().double_value)
        self.pixels_per_cm: float = float(self.get_parameter('pixels_per_cm').get_parameter_value().double_value)

        qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )

        self.bridge = CvBridge()
        self._lock = threading.Lock()
        self._latest_zed: Optional[np.ndarray] = None
        self._latest_usb: Optional[np.ndarray] = None

        if self.zed_enabled:
            self.create_subscription(Image, self.zed_topic, self._on_zed_image, qos)
        self._usb_cap = None
        if self.usb_use_opencv:
            self._usb_cap = cv2.VideoCapture(self.usb_device_index)
            if self._usb_cap is None or not self._usb_cap.isOpened():
                self.get_logger().error(f'Failed to open USB camera index {self.usb_device_index}. Falling back to ROS topic {self.usb_topic}.')
                self.usb_use_opencv = False
            else:
                # Configure resolution if provided
                if self.usb_width > 0:
                    self._usb_cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(self.usb_width))
                if self.usb_height > 0:
                    self._usb_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(self.usb_height))
                self.get_logger().info(
                    f'Using OpenCV VideoCapture (index={self.usb_device_index}, {self.usb_width}x{self.usb_height}) for USB camera.'
                )
        if not self.usb_use_opencv:
            self.create_subscription(Image, self.usb_topic, self._on_usb_image, qos)

        period = 1.0 / max(self.max_fps, 1.0)
        self._timer = self.create_timer(period, self._on_timer)

        # Prepare window early so UI shows immediately
        try:
            cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        except Exception:
            pass

        mode = 'OpenCV' if self.usb_use_opencv else 'ROS topic'
        zed_src = self.zed_topic if self.zed_enabled else 'disabled'
        usb_src = self.usb_topic if not self.usb_use_opencv else f'index {self.usb_device_index}'
        self.get_logger().info(f"ZED: {zed_src} | USB: {mode} ({usb_src}) | px/cm={self.pixels_per_cm}")

    def _convert(self, msg: Image) -> Optional[np.ndarray]:
        try:
            img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            return img
        except CvBridgeError as e:
            self.get_logger().warn(f'CV bridge error: {e}')
            return None

    def _resize_to_height(self, img: np.ndarray, height: int) -> np.ndarray:
        h, w = img.shape[:2]
        if h == 0 or w == 0:
            return img
        scale = height / float(h)
        new_w = max(1, int(round(w * scale)))
        return cv2.resize(img, (new_w, height), interpolation=cv2.INTER_AREA)

    def _draw_crosshair(self, img: np.ndarray, color: Tuple[int, int, int] = (0, 255, 0), offset_px: Tuple[int, int] = (0, 0)) -> None:
        h, w = img.shape[:2]
        cx, cy = w // 2, h // 2
        ox, oy = offset_px
        cx += int(round(ox))
        cy += int(round(oy))
        length = max(10, min(w, h) // 20)
        thickness = max(1, min(w, h) // 200)
        if 0 <= cx < w and 0 <= cy < h:
            cv2.line(img, (max(0, cx - length), cy), (min(w - 1, cx + length), cy), color, thickness)
            cv2.line(img, (cx, max(0, cy - length)), (cx, min(h - 1, cy + length)), color, thickness)

    def _compose_panel(self, left: Optional[np.ndarray], right: Optional[np.ndarray]) -> Optional[np.ndarray]:
        if left is None and right is None:
            return None

        target_h = self.resize_height
        # If only right panel is present and left is disabled, show single view
        if not self.zed_enabled and right is not None and left is None:
            disp = self._resize_to_height(right, target_h)
            # Draw crosshair after resizing, using cm->px scaling
            offset_px = (
                int(round(self.crosshair_offset_x_cm * self.pixels_per_cm)),
                int(round(self.crosshair_offset_y_cm * self.pixels_per_cm)),
            )
            self._draw_crosshair(disp, offset_px=offset_px)
            return disp

        panels = []
        # Left (ZED)
        if left is None:
            panels.append(np.zeros((target_h, target_h, 3), dtype=np.uint8))
        else:
            panels.append(self._resize_to_height(left, target_h))
        # Right (USB): draw crosshair after resize with offset
        if right is None:
            usb_disp = np.zeros((target_h, target_h, 3), dtype=np.uint8)
        else:
            usb_disp = self._resize_to_height(right, target_h)
            offset_px = (
                int(round(self.crosshair_offset_x_cm * self.pixels_per_cm)),
                int(round(self.crosshair_offset_y_cm * self.pixels_per_cm)),
            )
            self._draw_crosshair(usb_disp, offset_px=offset_px)
        panels.append(usb_disp)

        max_h = max(p.shape[0] for p in panels)
        max_w = max(p.shape[1] for p in panels)
        padded = []
        for p in panels:
            h, w = p.shape[:2]
            top = (max_h - h) // 2
            bottom = max_h - h - top
            left_pad = (max_w - w) // 2
            right_pad = max_w - w - left_pad
            padded.append(cv2.copyMakeBorder(p, top, bottom, left_pad, right_pad, cv2.BORDER_CONSTANT, value=(0, 0, 0)))

        canvas = np.concatenate(padded, axis=1)
        return canvas

    def _on_zed_image(self, msg: Image) -> None:
        img = self._convert(msg)
        if img is None:
            return
        with self._lock:
            self._latest_zed = img

    def _on_usb_image(self, msg: Image) -> None:
        img = self._convert(msg)
        if img is None:
            return
        with self._lock:
            self._latest_usb = img

    def _on_timer(self) -> None:
        # If using OpenCV for USB, grab a frame each tick
        if self.usb_use_opencv and self._usb_cap is not None:
            ok, frame = self._usb_cap.read()
            if ok and frame is not None:
                self._draw_crosshair(frame)
                with self._lock:
                    self._latest_usb = frame

        with self._lock:
            zed = None if self._latest_zed is None else self._latest_zed.copy()
            usb = None if self._latest_usb is None else self._latest_usb.copy()

        panel = self._compose_panel(zed, usb)
        if panel is None:
            # Show placeholder canvas so window is visible even before frames arrive
            h = self.resize_height
            w = h * (2 if self.zed_enabled else 1)
            panel = np.zeros((h, w, 3), dtype=np.uint8)
            cv2.putText(panel, 'Waiting for camera...', (10, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)

        try:
            cv2.imshow(self.window_name, panel)
            key = cv2.waitKey(1) & 0xFF
            if key == 27 or key == ord('q'):
                self.get_logger().info('Exit requested by user (ESC/q).')
                rclpy.shutdown()
        except Exception as exc:
            # Likely no display available
            self.get_logger().error(f'OpenCV display error: {exc}')
            time.sleep(1.0)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = DualCameraViewer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        # Release camera if used
        try:
            if hasattr(node, '_usb_cap') and node._usb_cap is not None:
                node._usb_cap.release()
        except Exception:
            pass
        cv2.destroyAllWindows()
        rclpy.shutdown()


if __name__ == '__main__':
    main()


