#!/usr/bin/env python3
import math
import time
from typing import List, Optional, Tuple
from collections import deque

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, Float32
from rcl_interfaces.msg import ParameterDescriptor, FloatingPointRange


class PIDController:
    """PID kontrolcü sınıfı"""
    def __init__(self, kp: float, ki: float, kd: float, output_limit: float = 1.0):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.output_limit = output_limit
        
        self.prev_error = 0.0
        self.integral = 0.0
        self.last_time = time.time()
        
    def compute(self, error: float) -> float:
        current_time = time.time()
        dt = current_time - self.last_time
        
        if dt > 0:
            # Integral term
            self.integral += error * dt
            
            # Derivative term
            derivative = (error - self.prev_error) / dt if dt > 0 else 0.0
            
            # PID output
            output = self.kp * error + self.ki * self.integral + self.kd * derivative
            
            # Anti-windup
            output = max(-self.output_limit, min(self.output_limit, output))
            
            # Update state
            self.prev_error = error
            self.last_time = current_time
            
            return output
        
        return 0.0
    
    def reset(self):
        """PID durumunu sıfırla"""
        self.prev_error = 0.0
        self.integral = 0.0
        self.last_time = time.time()


class LidarCenteringNode(Node):
    def __init__(self) -> None:
        super().__init__('lidar_centering_node')

        # Parameters with better descriptions and ranges
        self.declare_parameter('scan_topic', '/scan', 
                             ParameterDescriptor(description='Laser scan topic name'))
        self.declare_parameter('cmd_vel_topic', '/cmd_vel',
                             ParameterDescriptor(description='Command velocity topic name'))
        
        # Speed parameters
        self.declare_parameter('forward_speed', 4.0,
                             ParameterDescriptor(description='Forward speed in m/s',
                                               floating_point_range=[FloatingPointRange(from_value=0.0, to_value=5.0, step=0.1)]))
        self.declare_parameter('min_speed', 2.0,
                             ParameterDescriptor(description='Minimum forward speed in m/s',
                                               floating_point_range=[FloatingPointRange(from_value=0.0, to_value=2.0, step=0.05)]))
        
        # Control parameters
        self.declare_parameter('kp_lateral', 1.0,
                             ParameterDescriptor(description='Lateral control proportional gain',
                                               floating_point_range=[FloatingPointRange(from_value=0.1, to_value=5.0, step=0.1)]))
        self.declare_parameter('ki_lateral', 0.1,
                             ParameterDescriptor(description='Lateral control integral gain',
                                               floating_point_range=[FloatingPointRange(from_value=0.0, to_value=1.0, step=0.01)]))
        self.declare_parameter('kd_lateral', 0.05,
                             ParameterDescriptor(description='Lateral control derivative gain',
                                               floating_point_range=[FloatingPointRange(from_value=0.0, to_value=1.0, step=0.01)]))
        
        self.declare_parameter('kp_heading', 1.2,
                             ParameterDescriptor(description='Heading control proportional gain',
                                               floating_point_range=[FloatingPointRange(from_value=0.1, to_value=5.0, step=0.1)]))
        self.declare_parameter('ki_heading', 0.05,
                             ParameterDescriptor(description='Heading control integral gain',
                                               floating_point_range=[FloatingPointRange(from_value=0.0, to_value=1.0, step=0.01)]))
        self.declare_parameter('kd_heading', 0.02,
                             ParameterDescriptor(description='Heading control derivative gain',
                                               floating_point_range=[FloatingPointRange(from_value=0.0, to_value=1.0, step=0.01)]))
        
        # Safety parameters
        self.declare_parameter('min_range', 0.05,
                             ParameterDescriptor(description='Minimum valid range in meters',
                                               floating_point_range=[FloatingPointRange(from_value=0.01, to_value=1.0, step=0.01)]))
        self.declare_parameter('max_range', 10.0,
                             ParameterDescriptor(description='Maximum valid range in meters',
                                               floating_point_range=[FloatingPointRange(from_value=1.0, to_value=20.0, step=0.5)]))
        
        # Sector parameters
        self.declare_parameter('side_sector_deg', 40.0,
                             ParameterDescriptor(description='Side sector half-width in degrees',
                                               floating_point_range=[FloatingPointRange(from_value=10.0, to_value=90.0, step=5.0)]))
        self.declare_parameter('front_sector_deg', 30.0,
                             ParameterDescriptor(description='Front sector half-width in degrees',
                                               floating_point_range=[FloatingPointRange(from_value=10.0, to_value=60.0, step=5.0)]))
        
        # Distance thresholds
        self.declare_parameter('front_stop_distance', 0.6,
                             ParameterDescriptor(description='Distance to stop in front in meters',
                                               floating_point_range=[FloatingPointRange(from_value=0.2, to_value=2.0, step=0.1)]))
        self.declare_parameter('front_slow_distance', 1.0,
                             ParameterDescriptor(description='Distance to start slowing down in front in meters',
                                               floating_point_range=[FloatingPointRange(from_value=0.5, to_value=3.0, step=0.1)]))
        self.declare_parameter('side_clearance', 0.6,
                             ParameterDescriptor(description='Desired side clearance in meters',
                                               floating_point_range=[FloatingPointRange(from_value=0.3, to_value=2.0, step=0.1)]))
        
        # Performance parameters
        self.declare_parameter('max_angular_speed', 1.2,
                             ParameterDescriptor(description='Maximum angular speed in rad/s',
                                               floating_point_range=[FloatingPointRange(from_value=0.5, to_value=3.0, step=0.1)]))
        self.declare_parameter('emergency_stop_distance', 0.3,
                             ParameterDescriptor(description='Emergency stop distance in meters',
                                               floating_point_range=[FloatingPointRange(from_value=0.1, to_value=1.0, step=0.05)]))
        self.declare_parameter('smoothing_factor', 0.7,
                             ParameterDescriptor(description='Command smoothing factor (0-1)',
                                               floating_point_range=[FloatingPointRange(from_value=0.0, to_value=1.0, step=0.1)]))
        
        # Get parameter values
        self._get_parameters()
        
        # Initialize PID controllers
        self.lateral_pid = PIDController(self.kp_lateral, self.ki_lateral, self.kd_lateral, self.max_angular_speed)
        self.heading_pid = PIDController(self.kp_heading, self.ki_heading, self.kd_heading, self.max_angular_speed)
        
        # Publishers and subscribers
        self.cmd_pub = self.create_publisher(Twist, self.cmd_vel_topic, 10)
        self.scan_sub = self.create_subscription(LaserScan, self.scan_topic, self.scan_callback, 10)
        
        # Additional publishers for monitoring
        self.lateral_error_pub = self.create_publisher(Float32, '~/lateral_error', 10)
        self.heading_error_pub = self.create_publisher(Float32, '~/heading_error', 10)
        self.safety_status_pub = self.create_publisher(Bool, '~/safety_status', 10)
        
        # State variables
        self.last_cmd = Twist()
        self.emergency_stop = False
        self.last_scan_time = 0.0
        self.scan_timeout = 0.5  # seconds
        
        # Command smoothing
        self.cmd_history = deque(maxlen=5)
        
        # Timer for safety checks
        self.safety_timer = self.create_timer(0.1, self.safety_check)
        
        self.get_logger().info(
            f"Enhanced Lidar centering started. Sub: {self.scan_topic}, Pub: {self.cmd_vel_topic}")
        self.get_logger().info(f"PID gains - Lateral: P={self.kp_lateral}, I={self.ki_lateral}, D={self.kd_lateral}")
        self.get_logger().info(f"PID gains - Heading: P={self.kp_heading}, I={self.ki_heading}, D={self.kd_heading}")

    def _get_parameters(self):
        """Parametreleri al ve sınıf değişkenlerine ata"""
        self.scan_topic = self.get_parameter('scan_topic').get_parameter_value().string_value
        self.cmd_vel_topic = self.get_parameter('cmd_vel_topic').get_parameter_value().string_value
        self.forward_speed = float(self.get_parameter('forward_speed').value)
        self.min_speed = float(self.get_parameter('min_speed').value)
        
        # Control gains
        self.kp_lateral = float(self.get_parameter('kp_lateral').value)
        self.ki_lateral = float(self.get_parameter('ki_lateral').value)
        self.kd_lateral = float(self.get_parameter('kd_lateral').value)
        self.kp_heading = float(self.get_parameter('kp_heading').value)
        self.ki_heading = float(self.get_parameter('ki_heading').value)
        self.kd_heading = float(self.get_parameter('kd_heading').value)
        
        # Safety parameters
        self.min_range = float(self.get_parameter('min_range').value)
        self.max_range = float(self.get_parameter('max_range').value)
        self.emergency_stop_distance = float(self.get_parameter('emergency_stop_distance').value)
        
        # Sector parameters
        self.side_sector_deg = float(self.get_parameter('side_sector_deg').value)
        self.front_sector_deg = float(self.get_parameter('front_sector_deg').value)
        
        # Distance thresholds
        self.front_stop_distance = float(self.get_parameter('front_stop_distance').value)
        self.front_slow_distance = float(self.get_parameter('front_slow_distance').value)
        self.side_clearance = float(self.get_parameter('side_clearance').value)
        
        # Performance parameters
        self.max_angular_speed = float(self.get_parameter('max_angular_speed').value)
        self.smoothing_factor = float(self.get_parameter('smoothing_factor').value)

    def scan_callback(self, scan: LaserScan) -> None:
        """Laser scan callback - geliştirilmiş hata yönetimi ve güvenlik kontrolleri"""
        if not scan.ranges:
            self.get_logger().warn_once("Empty scan received")
            return
            
        current_time = time.time()
        self.last_scan_time = current_time
        
        # Emergency stop check
        if self._check_emergency_stop(scan):
            self.emergency_stop = True
            self._publish_emergency_stop()
            return
        
        self.emergency_stop = False
        
        # Process scan data
        ranges = list(scan.ranges)
        ranges = [self._clamp_range(r, scan.range_min, scan.range_max) for r in ranges]
        
        # Compute control commands
        cmd = self._compute_control_command(scan, ranges)
        
        # Smooth commands
        cmd = self._smooth_command(cmd)
        
        # Publish command
        self.cmd_pub.publish(cmd)
        self.last_cmd = cmd

    def _check_emergency_stop(self, scan: LaserScan) -> bool:
        """Acil durum durdurma kontrolü"""
        if not scan.ranges:
            return False
            
        # Check front sector for very close obstacles
        front_indices = self._get_sector_indices(scan, math.pi, math.radians(15.0))
        if front_indices:
            front_distances = [scan.ranges[i] for i in front_indices if i < len(scan.ranges)]
            front_distances = [d for d in front_distances if math.isfinite(d) and d > 0]
            
            if front_distances and min(front_distances) < self.emergency_stop_distance:
                self.get_logger().warn(f"Emergency stop triggered! Front distance: {min(front_distances):.3f}m")
                return True
                
        return False

    def _compute_control_command(self, scan: LaserScan, ranges: List[float]) -> Twist:
        """Geliştirilmiş kontrol komutu hesaplama"""
        cmd = Twist()
        
        # Get sector distances
        left_dist, right_dist, front_dist = self._get_sector_distances(scan, ranges)
        
        # Forward speed control with better safety
        cmd.linear.x = self._compute_forward_speed(front_dist)
        
        # Angular control using PID
        lateral_error, heading_error = self._compute_errors(left_dist, right_dist, scan, ranges)
        
        # PID control
        lateral_cmd = self.lateral_pid.compute(lateral_error)
        heading_cmd = self.heading_pid.compute(heading_error)
        
        # Combine commands
        cmd.angular.z = lateral_cmd + heading_cmd
        
        # Apply angular velocity limits
        cmd.angular.z = max(-self.max_angular_speed, min(self.max_angular_speed, cmd.angular.z))
        
        # Publish errors for monitoring
        self._publish_errors(lateral_error, heading_error)
        
        return cmd

    def _get_sector_distances(self, scan: LaserScan, ranges: List[float]) -> Tuple[Optional[float], Optional[float], Optional[float]]:
        """Sektör mesafelerini hesapla"""
        # NEW CONFIGURATION: Front ~ 180deg, Left ~ 270deg (-90deg), Right ~ 90deg
        left_indices = self._get_sector_indices(scan, -math.pi/2, math.radians(self.side_sector_deg))
        right_indices = self._get_sector_indices(scan, math.pi/2, math.radians(self.side_sector_deg))
        front_indices = self._get_sector_indices(scan, math.pi, math.radians(self.front_sector_deg))
        
        left_dist = self._robust_mean([ranges[i] for i in left_indices if i < len(ranges)])
        right_dist = self._robust_mean([ranges[i] for i in right_indices if i < len(ranges)])
        front_dist = self._robust_min([ranges[i] for i in front_indices if i < len(ranges)])
        
        return left_dist, right_dist, front_dist

    def _get_sector_indices(self, scan: LaserScan, center_angle: float, half_width: float) -> List[int]:
        """Belirli bir açı penceresi için indeksleri hesapla"""
        start_ang = center_angle - half_width
        end_ang = center_angle + half_width
        
        # Normalize angles
        start_ang = self._normalize_angle(start_ang)
        end_ang = self._normalize_angle(end_ang)
        
        angle_min = scan.angle_min
        angle_inc = scan.angle_increment
        count = len(scan.ranges)
        
        start_idx = max(0, int((start_ang - angle_min) / angle_inc))
        end_idx = min(count - 1, int((end_ang - angle_min) / angle_inc))
        
        if end_idx < start_idx:
            # Handle wrap-around case
            indices = list(range(start_idx, count)) + list(range(0, end_idx + 1))
        else:
            indices = list(range(start_idx, end_idx + 1))
            
        return indices

    def _normalize_angle(self, angle: float) -> float:
        """Açıyı -π ile π arasında normalize et"""
        while angle > math.pi:
            angle -= 2 * math.pi
        while angle < -math.pi:
            angle += 2 * math.pi
        return angle

    def _compute_forward_speed(self, front_dist: Optional[float]) -> float:
        """İleri hız hesaplama - geliştirilmiş güvenlik"""
        if front_dist is None:
            return self.forward_speed
            
        if front_dist < self.front_stop_distance:
            return 0.0
        elif front_dist < self.front_slow_distance:
            # Smooth speed reduction
            scale = (front_dist - self.front_stop_distance) / (self.front_slow_distance - self.front_stop_distance)
            scale = max(0.0, min(1.0, scale))
            speed = self.forward_speed * scale
            return max(self.min_speed, speed)
        else:
            return self.forward_speed

    def _compute_errors(self, left_dist: Optional[float], right_dist: Optional[float], 
                       scan: LaserScan, ranges: List[float]) -> Tuple[float, float]:
        """Lateral ve heading hatalarını hesapla"""
        lateral_error = 0.0
        heading_error = 0.0
        
        # Lateral error (left-right balance)
        # With new angle configuration: Left=-π/2 (270°), Right=π/2 (90°)
        if left_dist is not None and right_dist is not None:
            # Both sides visible - center between walls
            # Positive error = turn right (need to move left)
            # Negative error = turn left (need to move right)
            lateral_error = left_dist - right_dist
        elif left_dist is not None:
            # Only left side visible
            lateral_error = left_dist - self.side_clearance
        elif right_dist is not None:
            # Only right side visible
            lateral_error = -(right_dist - self.side_clearance)
        
        # Heading error from front sector asymmetry
        front_indices = self._get_sector_indices(scan, math.pi, math.radians(self.front_sector_deg))
        if front_indices:
            heading_error = self._compute_heading_bias(scan, ranges, front_indices)
        
        return lateral_error, heading_error

    def _compute_heading_bias(self, scan: LaserScan, ranges: List[float], indices: List[int]) -> float:
        """Geliştirilmiş heading bias hesaplama"""
        angle_min = scan.angle_min
        angle_inc = scan.angle_increment
        weighted_sum = 0.0
        total_weight = 0.0
        
        for i in indices:
            if i >= len(ranges):
                continue
                
            angle = angle_min + i * angle_inc
            distance = ranges[i]
            
            if math.isfinite(distance) and distance > 0:
                # Weight by inverse distance and angle significance
                weight = 1.0 / max(distance, 0.1)
                # Calculate bias relative to front direction (π radians)
                # Positive for left bias, negative for right bias
                angle_from_front = self._normalize_angle(angle - math.pi)
                weighted_sum += weight * math.sin(angle_from_front)
                total_weight += weight
        
        if total_weight > 1e-6:
            return weighted_sum / total_weight
        return 0.0

    def _smooth_command(self, cmd: Twist) -> Twist:
        """Komut yumuşatma"""
        if not self.cmd_history:
            self.cmd_history.append(cmd)
            return cmd
        
        # Exponential smoothing
        smoothed_cmd = Twist()
        smoothed_cmd.linear.x = (self.smoothing_factor * cmd.linear.x + 
                               (1 - self.smoothing_factor) * self.last_cmd.linear.x)
        smoothed_cmd.angular.z = (self.smoothing_factor * cmd.angular.z + 
                                (1 - self.smoothing_factor) * self.last_cmd.angular.z)
        
        self.cmd_history.append(smoothed_cmd)
        return smoothed_cmd

    def _publish_errors(self, lateral_error: float, heading_error: float):
        """Hata değerlerini yayınla"""
        lateral_msg = Float32()
        lateral_msg.data = lateral_error
        self.lateral_error_pub.publish(lateral_msg)
        
        heading_msg = Float32()
        heading_msg.data = heading_error
        self.heading_error_pub.publish(heading_msg)

    def _publish_emergency_stop(self):
        """Acil durum durdurma komutu yayınla"""
        cmd = Twist()
        cmd.linear.x = 0.0
        cmd.angular.z = 0.0
        self.cmd_pub.publish(cmd)
        
        # Publish safety status
        safety_msg = Bool()
        safety_msg.data = False
        self.safety_status_pub.publish(safety_msg)

    def safety_check(self):
        """Güvenlik kontrolü - scan timeout ve diğer kontroller"""
        current_time = time.time()
        
        # Check for scan timeout
        if current_time - self.last_scan_time > self.scan_timeout:
            if not self.emergency_stop:
                self.get_logger().warn("Scan timeout detected, stopping robot")
                self._publish_emergency_stop()
                self.emergency_stop = True
        
        # Publish safety status
        safety_msg = Bool()
        safety_msg.data = not self.emergency_stop
        self.safety_status_pub.publish(safety_msg)

    def _desired_side_clearance(self) -> float:
        """İstenen yan mesafe - artık parametre olarak kullanılıyor"""
        return self.side_clearance

    def _clamp_range(self, r: float, rmin: float, rmax: float) -> float:
        """Range değerini sınırla ve temizle"""
        if r is None or math.isnan(r) or math.isinf(r):
            return float('inf')
        r = max(self.min_range if self.min_range > 0 else rmin, 
                min(self.max_range if self.max_range > 0 else rmax, r))
        return r

    def _robust_mean(self, vals: List[float]) -> Optional[float]:
        """Gürültüye dayanıklı ortalama hesaplama"""
        finite = [v for v in vals if math.isfinite(v)]
        if not finite:
            return None
        
        # Trimmed mean for robustness
        finite.sort()
        k = max(1, int(0.1 * len(finite)))
        trimmed = finite[k:-k] if len(finite) > 2 * k else finite
        return sum(trimmed) / len(trimmed)

    def _robust_min(self, vals: List[float]) -> Optional[float]:
        """Gürültüye dayanıklı minimum hesaplama"""
        finite = [v for v in vals if math.isfinite(v)]
        if not finite:
            return None
        return min(finite)

    def on_shutdown(self):
        """Node kapatılırken güvenli durdurma"""
        self.get_logger().info("Shutting down lidar centering node, stopping robot")
        cmd = Twist()
        cmd.linear.x = 0.0
        cmd.angular.z = 0.0
        self.cmd_pub.publish(cmd)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = LidarCenteringNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Keyboard interrupt received")
    finally:
        node.on_shutdown()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
