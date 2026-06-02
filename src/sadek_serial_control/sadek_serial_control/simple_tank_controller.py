#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String
import serial
import threading
import time

class SimpleTankController(Node):
    def __init__(self):
        super().__init__('simple_tank_controller')
        
        # Parametreler
        self.declare_parameter('serial_port', '/dev/ttyUSB0')
        self.declare_parameter('baud_rate', 115200)
        self.declare_parameter('max_speed', 150)
        self.declare_parameter('track_width', 0.5)  # Tekerlekler arası mesafe
        
        self.serial_port = self.get_parameter('serial_port').get_parameter_value().string_value
        self.baud_rate = self.get_parameter('baud_rate').get_parameter_value().integer_value
        self.max_speed = self.get_parameter('max_speed').get_parameter_value().integer_value
        self.track_width = self.get_parameter('track_width').get_parameter_value().double_value
        
        # Serial bağlantı
        self.serial_connection = None
        self.connect_arduino()
        
        # ROS2 subscribers/publishers
        self.cmd_vel_sub = self.create_subscription(
            Twist, 'cmd_vel', self.cmd_vel_callback, 10)
        self.status_pub = self.create_publisher(String, 'tank_status', 10)
        
        # Serial okuma thread
        if self.serial_connection:
            self.serial_thread = threading.Thread(target=self.serial_reader, daemon=True)
            self.serial_thread.start()
        
        # Timer
        self.status_timer = self.create_timer(1.0, self.request_status)
        
        self.get_logger().info(f'Simple Tank Controller başlatıldı: {self.serial_port}')

    def connect_arduino(self):
        """Arduino'ya bağlan"""
        try:
            self.serial_connection = serial.Serial(
                port=self.serial_port,
                baudrate=self.baud_rate,
                timeout=1.0
            )
            time.sleep(2)  # Arduino başlatılması için bekle
            
            # Test komutu gönder
            self.serial_connection.write(b"STATUS\n")
            time.sleep(0.1)
            
            if self.serial_connection.in_waiting > 0:
                response = self.serial_connection.readline().decode().strip()
                if "STATUS:" in response:
                    self.get_logger().info(f'Arduino bağlandı: {response}')
                    return True
            
            self.get_logger().warn('Arduino yanıt vermedi ama port açık')
            return True
            
        except Exception as e:
            self.get_logger().error(f'Arduino bağlantı hatası: {str(e)}')
            self.serial_connection = None
            return False

    def cmd_vel_callback(self, msg):
        """Twist mesajını tank drive komutuna çevir"""
        if not self.serial_connection:
            self.get_logger().warn('Arduino bağlı değil!')
            return
        
        # Tank drive hesaplaması
        linear_vel = msg.linear.x  # m/s
        angular_vel = msg.angular.z  # rad/s
        
        # Differential drive formülü
        left_vel = linear_vel - (angular_vel * self.track_width / 2.0)
        right_vel = linear_vel + (angular_vel * self.track_width / 2.0)
        
        # PWM'e çevir (basit scaling)
        left_pwm = int(left_vel * 50)  # 1 m/s = 50 PWM
        right_pwm = int(right_vel * 50)
        
        # Sınırla
        left_pwm = max(-self.max_speed, min(self.max_speed, left_pwm))
        right_pwm = max(-self.max_speed, min(self.max_speed, right_pwm))
        
        # Arduino'ya gönder
        self.send_tank_command(left_pwm, right_pwm)
        
        self.get_logger().debug(f'Tank Drive: L={left_pwm}, R={right_pwm}')

    def send_tank_command(self, left, right):
        """Tank drive komutu gönder"""
        if not self.serial_connection:
            return
        
        try:
            command = f"TANK:{left},{right}\n"
            self.serial_connection.write(command.encode())
        except Exception as e:
            self.get_logger().error(f'Komut gönderme hatası: {str(e)}')

    def request_status(self):
        """Arduino'dan durum bilgisi iste"""
        if self.serial_connection:
            try:
                self.serial_connection.write(b"STATUS\n")
            except:
                pass

    def serial_reader(self):
        """Arduino'dan gelen mesajları oku"""
        while rclpy.ok() and self.serial_connection:
            try:
                if self.serial_connection.in_waiting > 0:
                    line = self.serial_connection.readline().decode().strip()
                    if line:
                        self.process_arduino_message(line)
            except Exception as e:
                self.get_logger().error(f'Serial okuma hatası: {str(e)}')
                time.sleep(0.1)

    def process_arduino_message(self, message):
        """Arduino mesajlarını işle"""
        if message.startswith("STATUS:"):
            self.status_pub.publish(String(data=message))
            self.get_logger().debug(f'Arduino: {message}')
        elif message.startswith("TANK_OK:"):
            self.get_logger().debug(f'Arduino ACK: {message}')
        else:
            self.get_logger().info(f'Arduino: {message}')

    def destroy_node(self):
        """Temizlik"""
        if self.serial_connection:
            self.send_tank_command(0, 0)  # Dur
            time.sleep(0.1)
            self.serial_connection.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    
    try:
        node = SimpleTankController()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
