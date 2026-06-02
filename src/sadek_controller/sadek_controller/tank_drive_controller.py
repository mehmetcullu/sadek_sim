#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import JointState
from nav_msgs.msg import Odometry
from std_msgs.msg import Float64MultiArray
import math
import tf2_ros
from tf2_ros import TransformBroadcaster
from geometry_msgs.msg import TransformStamped
import numpy as np

class TankDriveController(Node):
    def __init__(self):
        super().__init__('tank_drive_controller')
        
        # Robot parametreleri
        self.wheel_radius = 0.225  # Tekerlek yarıçapı (m)
        self.wheel_separation = 0.86  # Tekerlekler arası mesafe (m)
        self.wheel_base = 0.4  # Ön-arka tekerlek mesafesi (m)
        
        # Robot durumu
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.vx = 0.0
        self.vth = 0.0
        
        # Tekerlek hızları
        self.left_wheel_vel = 0.0
        self.right_wheel_vel = 0.0
        
        # Son güncelleme zamanı
        self.last_time = self.get_clock().now()
        
        # Publishers
        self.joint_cmd_pub = self.create_publisher(
            Float64MultiArray, 
            '/velocity_controller/commands', 
            10
        )
        
        self.odom_pub = self.create_publisher(
            Odometry, 
            '/odom', 
            10
        )
        
        # Subscribers
        self.cmd_vel_sub = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )
        
        self.joint_state_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )
        
        # TF Broadcaster
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # Timer
        self.timer = self.create_timer(0.02, self.update_odometry)  # 50 Hz
        
        self.get_logger().info('Tank Drive Controller başlatıldı - 4 Tekerlek')
        
    def cmd_vel_callback(self, msg):
        """cmd_vel mesajını al ve tekerlek hızlarını hesapla"""
        linear_vel = msg.linear.x
        angular_vel = msg.angular.z
        
        # Tank drive kinematiği - Differential drive formülü
        # v_left = v_robot - (ω_robot * L) / 2
        # v_right = v_robot + (ω_robot * L) / 2
        left_linear_vel = linear_vel - (angular_vel * self.wheel_separation / 2.0)
        right_linear_vel = linear_vel + (angular_vel * self.wheel_separation / 2.0)
        
        # Radyan/saniye'ye çevir (tekerlek açısal hızı)
        # Pozitif lineer hız = ileri hareket
        # Pozitif açısal hız = sola dönüş (sol tekerlek yavaşlar, sağ hızlanır)
        self.left_wheel_vel = left_linear_vel / self.wheel_radius
        self.right_wheel_vel = right_linear_vel / self.wheel_radius
        
        # Hız sınırlaması (güvenlik için)
        max_wheel_vel = 10.0  # rad/s
        self.left_wheel_vel = max(-max_wheel_vel, min(max_wheel_vel, self.left_wheel_vel))
        self.right_wheel_vel = max(-max_wheel_vel, min(max_wheel_vel, self.right_wheel_vel))
        
        # Debug için log
        self.get_logger().info(f'Linear: {linear_vel:.2f}, Angular: {angular_vel:.2f} -> Left: {self.left_wheel_vel:.2f}, Right: {self.right_wheel_vel:.2f}')
        
        # Tekerlek komutlarını gönder
        self.send_wheel_commands()
        
    def send_wheel_commands(self):
        """4 tekerleğe komut gönder"""
        cmd_msg = Float64MultiArray()
        
        # Sol taraf tekerlekler (aynı hızda)
        left_vel = self.left_wheel_vel
        
        # Sağ taraf tekerlekler (aynı hızda)  
        right_vel = self.right_wheel_vel
        
        # 4 tekerlek sırası: sol_on, sol_arka, sag_on, sag_arka
        cmd_msg.data = [
            left_vel,   # sol_on_teker
            left_vel,   # sol_arka_teker
            right_vel,  # sag_on_teker
            right_vel   # sag_arka_teker
        ]
        
        self.joint_cmd_pub.publish(cmd_msg)
        
    def joint_state_callback(self, msg):
        """Joint state'lerden tekerlek hızlarını al"""
        try:
            # Joint isimlerini ve hızlarını kontrol et
            if not msg.name or not msg.velocity or len(msg.name) != len(msg.velocity):
                return
                
            # Sol ön tekerlek hızı
            if 'sol_on_teker' in msg.name:
                sol_on_idx = msg.name.index('sol_on_teker')
                sol_on_vel = msg.velocity[sol_on_idx]
            else:
                sol_on_vel = 0.0
            
            # Sağ ön tekerlek hızı
            if 'sag_on_teker' in msg.name:
                sag_on_idx = msg.name.index('sag_on_teker')
                sag_on_vel = msg.velocity[sag_on_idx]
            else:
                sag_on_vel = 0.0
            
            # Linear hızlara çevir
            # Joint state'lerden gelen hızlar doğrudan kullanılır
            # Eğer tekerlek yönleri ters ise, URDF'de düzeltilmeli
            left_linear_vel = sol_on_vel * self.wheel_radius
            right_linear_vel = sag_on_vel * self.wheel_radius
            
            # Robot hızlarını hesapla
            self.vx = (left_linear_vel + right_linear_vel) / 2.0
            self.vth = (right_linear_vel - left_linear_vel) / self.wheel_separation
            
        except (ValueError, IndexError) as e:
            # Sessizce devam et, sadece ilk birkaç kez log yaz
            pass
            
    def update_odometry(self):
        """Odometry güncelle"""
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        
        if dt > 0:
            # Pozisyon güncelle
            self.x += self.vx * math.cos(self.theta) * dt
            self.y += self.vx * math.sin(self.theta) * dt
            self.theta += self.vth * dt
            
            # Odometry mesajı oluştur
            odom_msg = Odometry()
            odom_msg.header.stamp = current_time.to_msg()
            odom_msg.header.frame_id = 'odom'
            odom_msg.child_frame_id = 'base_link'
            
            # Pozisyon
            odom_msg.pose.pose.position.x = self.x
            odom_msg.pose.pose.position.y = self.y
            odom_msg.pose.pose.position.z = 0.0
            
            # Orientasyon (quaternion)
            odom_msg.pose.pose.orientation.x = 0.0
            odom_msg.pose.pose.orientation.y = 0.0
            odom_msg.pose.pose.orientation.z = math.sin(self.theta / 2.0)
            odom_msg.pose.pose.orientation.w = math.cos(self.theta / 2.0)
            
            # Hız
            odom_msg.twist.twist.linear.x = self.vx
            odom_msg.twist.twist.linear.y = 0.0
            odom_msg.twist.twist.angular.z = self.vth
            
            self.odom_pub.publish(odom_msg)
            
            # TF transform
            self.publish_transform(current_time)
            
        self.last_time = current_time
        
    def publish_transform(self, current_time):
        """TF transform yayınla"""
        t = TransformStamped()
        t.header.stamp = current_time.to_msg()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.translation.z = 0.0
        
        t.transform.rotation.x = 0.0
        t.transform.rotation.y = 0.0
        t.transform.rotation.z = math.sin(self.theta / 2.0)
        t.transform.rotation.w = math.cos(self.theta / 2.0)
        
        self.tf_broadcaster.sendTransform(t)

def main(args=None):
    rclpy.init(args=args)
    
    controller = TankDriveController()
    
    try:
        rclpy.spin(controller)
    except KeyboardInterrupt:
        pass
    finally:
        controller.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
