#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String, Float32, Int32, Bool
import serial
import serial.tools.list_ports
import threading
import time
import math


class SADEKSerialController(Node):
    def __init__(self):
        super().__init__('sadek_serial_controller')
        
        # Parameters
        self.declare_parameter('serial_port', '/dev/ttyUSB0')
        self.declare_parameter('baud_rate', 115200)
        self.declare_parameter('timeout', 1.0)
        self.declare_parameter('max_linear_speed', 170)  # SADEK için PWM limiti
        self.declare_parameter('max_angular_speed', 60.0)  # Maksimum dönüş açısı
        
        # Scaling parametreleri
        self.declare_parameter('linear_scale_factor', 85.0)  # 2 m/s = 170 PWM (170/2=85)
        self.declare_parameter('angular_scale_factor', 60.0)  # 1 rad/s = 60 derece
        self.declare_parameter('min_pwm_threshold', 10)      # Minimum PWM değeri
        self.declare_parameter('max_cmd_linear', 2.0)        # Maksimum kabul edilen linear hız
        self.declare_parameter('max_cmd_angular', 1.5)       # Maksimum kabul edilen angular hız
        
        # SADEK özel parametreleri - Tank Drive
        self.declare_parameter('enable_steering', False)     # Tank drive - steering yok
        self.declare_parameter('steering_sensitivity', 1.0)  # Direksiyon hassasiyeti (kullanılmıyor)
        self.declare_parameter('wheel_base', 0.8)           # Tekerlekler arası mesafe (m)
        self.declare_parameter('track_width', 0.78)         # Tekerlek izi genişliği (m)
        self.declare_parameter('tank_turn_ratio', 0.5)      # Tank dönüş oranı (0.5 = yarı hız)
        
        # Bağlantı parametreleri
        self.declare_parameter('auto_port_detection', False)  # Otomatik port tespiti KAPALI
        self.declare_parameter('auto_reconnect', False)       # Otomatik yeniden bağlanma
        
        # Get parameters
        self.serial_port = self.get_parameter('serial_port').get_parameter_value().string_value
        self.baud_rate = self.get_parameter('baud_rate').get_parameter_value().integer_value
        self.timeout = self.get_parameter('timeout').get_parameter_value().double_value
        self.max_linear_speed = self.get_parameter('max_linear_speed').get_parameter_value().integer_value
        self.max_angular_speed = self.get_parameter('max_angular_speed').get_parameter_value().double_value
        
        # Scaling parametreleri
        self.linear_scale_factor = self.get_parameter('linear_scale_factor').get_parameter_value().double_value
        self.angular_scale_factor = self.get_parameter('angular_scale_factor').get_parameter_value().double_value
        self.min_pwm_threshold = self.get_parameter('min_pwm_threshold').get_parameter_value().integer_value
        self.max_cmd_linear = self.get_parameter('max_cmd_linear').get_parameter_value().double_value
        self.max_cmd_angular = self.get_parameter('max_cmd_angular').get_parameter_value().double_value
        
        # SADEK özel parametreleri - Tank Drive
        self.enable_steering = self.get_parameter('enable_steering').get_parameter_value().bool_value
        self.steering_sensitivity = self.get_parameter('steering_sensitivity').get_parameter_value().double_value
        self.wheel_base = self.get_parameter('wheel_base').get_parameter_value().double_value
        self.track_width = self.get_parameter('track_width').get_parameter_value().double_value
        self.tank_turn_ratio = self.get_parameter('tank_turn_ratio').get_parameter_value().double_value
        
        # Bağlantı parametreleri
        self.auto_port_detection = self.get_parameter('auto_port_detection').get_parameter_value().bool_value
        self.auto_reconnect = self.get_parameter('auto_reconnect').get_parameter_value().bool_value
        
        # Serial connection
        self.serial_connection = None
        self.connect_to_arduino()
        
        # ROS2 subscribers
        self.cmd_vel_sub = self.create_subscription(
            Twist,
            'cmd_vel',
            self.cmd_vel_callback,
            10
        )
        
        # ROS2 publishers
        self.status_pub = self.create_publisher(String, 'sadek_status', 10)
        self.steer_angle_pub = self.create_publisher(Float32, 'current_steer_angle', 10)
        self.current_speed_pub = self.create_publisher(Int32, 'current_speed', 10)
        self.wheel_speeds_pub = self.create_publisher(String, 'wheel_speeds', 10)
        
        # Control variables
        self.current_steer_angle = 0.0
        self.current_speed = 0
        self.last_command_time = time.time()
        self.command_timeout = 0.5  # 500ms timeout
        
        # SADEK tank drive motor durumları (4 motor: m1, m3, m4, m6)
        self.motor_speeds = {
            'm1': 0,  # Sol ön motor
            'm3': 0,  # Sol arka motor
            'm4': 0,  # Sağ ön motor
            'm6': 0   # Sağ arka motor
        }
        
        # Start serial reader thread
        self.serial_thread = threading.Thread(target=self.serial_reader, daemon=True)
        self.serial_thread.start()
        
        # Timer for command timeout
        self.command_timer = self.create_timer(0.1, self.check_command_timeout)
        
        # Timer for connection monitoring
        self.connection_timer = self.create_timer(2.0, self.check_connection)
        
        self.get_logger().info(f'SADEK Serial Controller started on {self.serial_port}')

    def connect_to_arduino(self):
        """Arduino ile serial bağlantı kur - otomatik port seçimi ile"""
        # Önce belirtilen portu dene
        if self.try_connect_port(self.serial_port):
            return
        
        # Otomatik port tespiti kapalıysa sadece belirtilen portu dene
        if not self.auto_port_detection:
            self.get_logger().error(f'Port {self.serial_port} başarısız ve otomatik port tespiti kapalı!')
            self.serial_connection = None
            return
        
        # Belirtilen port başarısızsa, otomatik port bul
        self.get_logger().info(f'Port {self.serial_port} başarısız, otomatik port aranıyor...')
        
        # Mevcut portları listele
        available_ports = list(serial.tools.list_ports.comports())
        self.get_logger().info(f'Bulunan portlar: {[port.device for port in available_ports]}')
        
        # Arduino portlarını ara
        arduino_ports = []
        for port in available_ports:
            # Arduino'yu tanımlayan yaygın isimler
            if any(keyword in port.description.lower() for keyword in ['arduino', 'ch340', 'cp210', 'ftdi']):
                arduino_ports.append(port.device)
                self.get_logger().info(f'Arduino portu bulundu: {port.device} ({port.description})')
        
        # Arduino portlarını dene
        for port in arduino_ports:
            if self.try_connect_port(port):
                self.serial_port = port  # Başarılı portu güncelle
                self.get_logger().info(f'Arduino otomatik olarak {port} portunda bulundu')
                return
        
        # Hiçbir Arduino portu bulunamazsa, tüm portları dene
        self.get_logger().warn('Arduino portu bulunamadı, tüm portlar deneniyor...')
        for port in [p.device for p in available_ports]:
            if self.try_connect_port(port):
                self.serial_port = port
                self.get_logger().info(f'Bağlantı {port} portunda kuruldu')
                return
        
        # Hiçbir port başarılı değilse
        self.get_logger().error('Hiçbir portta Arduino bulunamadı!')
        self.serial_connection = None

    def try_connect_port(self, port):
        """Belirtilen portta Arduino bağlantısını dene"""
        try:
            # Portu test et
            test_connection = serial.Serial(
                port=port,
                baudrate=self.baud_rate,
                timeout=0.5  # Kısa timeout ile test
            )
            
            # Arduino'ya test komutu gönder
            test_connection.write(b"STATUS\n")
            time.sleep(0.1)
            
            # Yanıt bekle
            if test_connection.in_waiting > 0:
                response = test_connection.readline().decode().strip()
                test_connection.close()
                
                # Arduino yanıtı kontrol et
                if response.startswith("STATUS:") or response.startswith("CMD_ACK:"):
                    # Arduino bulundu, gerçek bağlantıyı kur
                    self.serial_connection = serial.Serial(
                        port=port,
                        baudrate=self.baud_rate,
                        timeout=self.timeout
                    )
                    time.sleep(2)  # Arduino'nun başlatılması için bekle
                    self.get_logger().info(f'SADEK Arduino {port} portunda başarıyla bağlandı')
                    return True
            
            test_connection.close()
            return False
            
        except Exception as e:
            self.get_logger().debug(f'Port {port} test edilemedi: {str(e)}')
            return False

    def cmd_vel_callback(self, msg):
        """Twist mesajını SADEK Tank Drive komutuna çevir"""
        if self.serial_connection is None:
            self.get_logger().warn('No serial connection available')
            return
        
        # Input sınırlama
        linear_input = max(-self.max_cmd_linear, min(self.max_cmd_linear, msg.linear.x))
        angular_input = max(-self.max_cmd_angular, min(self.max_cmd_angular, msg.angular.z))
        
        # Tank Drive hesaplaması
        left_speed, right_speed = self.calculate_tank_drive_speeds(linear_input, angular_input)
        
        # PWM değerlerine çevir
        left_pwm = self.velocity_to_pwm(left_speed)
        right_pwm = self.velocity_to_pwm(right_speed)
        
        self.send_tank_drive_command(left_pwm, right_pwm)
        self.last_command_time = time.time()
        
        # Debug log
        self.get_logger().debug(f'SADEK Tank Drive Input: linear={linear_input:.2f}, angular={angular_input:.2f} → '
                               f'Output: left_pwm={left_pwm}, right_pwm={right_pwm}')

    def calculate_tank_drive_speeds(self, linear_vel, angular_vel):
        """Tank drive için sol ve sağ motor hızlarını hesapla"""
        # Tank drive formülü: v_left = v_linear - (v_angular * track_width / 2)
        #                     v_right = v_linear + (v_angular * track_width / 2)
        
        half_track = self.track_width / 2.0
        
        left_speed = linear_vel - (angular_vel * half_track)
        right_speed = linear_vel + (angular_vel * half_track)
        
        return left_speed, right_speed
    
    def velocity_to_pwm(self, velocity):
        """Velocity'yi PWM değerine çevir"""
        velocity_abs = abs(velocity)
        if velocity_abs < 0.01:  # Çok küçük değerleri sıfırla
            return 0
        
        # Scaling factor kullanarak PWM hesapla
        pwm = int(velocity_abs * self.linear_scale_factor)
        
        # Minimum threshold uygula
        if pwm > 0 and pwm < self.min_pwm_threshold:
            pwm = self.min_pwm_threshold
        
        # Maksimum sınır
        pwm = min(pwm, self.max_linear_speed)
        
        # Geri gidiş için işaret
        if velocity < 0:
            pwm = -pwm
            
        return pwm

    def send_tank_drive_command(self, left_pwm, right_pwm):
        """SADEK Arduino'ya tank drive komutu gönder"""
        if self.serial_connection is None:
            return
        
        try:
            # Yeni komut formatı: "TANK:left_pwm,right_pwm\n"
            command = f"TANK:{left_pwm},{right_pwm}\n"
            self.serial_connection.write(command.encode())
            self.get_logger().debug(f'Sent Tank Drive command: {command.strip()}')
        except Exception as e:
            self.get_logger().error(f'Failed to send Tank Drive command: {str(e)}')

    def send_sadek_command(self, steer_angle, speed):
        """SADEK Arduino'ya komut gönder"""
        if self.serial_connection is None:
            return
        
        try:
            # SADEK komut formatı: "STEER:angle,SPEED:speed\n"
            command = f"STEER:{steer_angle:.1f},SPEED:{speed}\n"
            self.serial_connection.write(command.encode())
            self.get_logger().debug(f'Sent SADEK command: {command.strip()}')
        except Exception as e:
            self.get_logger().error(f'Failed to send SADEK command: {str(e)}')

    def check_command_timeout(self):
        """Komut timeout kontrolü - güvenlik için"""
        if time.time() - self.last_command_time > self.command_timeout:
            # Timeout durumunda dur
            if self.serial_connection:
                self.send_tank_drive_command(0, 0)
                self.get_logger().warn('Command timeout - stopping SADEK')

    def check_connection(self):
        """Bağlantı durumunu kontrol et ve gerekirse yeniden bağlan"""
        if self.serial_connection is None:
            if self.auto_reconnect:
                self.get_logger().info('Bağlantı kopmuş, yeniden bağlanmaya çalışılıyor...')
                self.connect_to_arduino()
            return
        
        try:
            # Bağlantının hala aktif olup olmadığını test et
            if not self.serial_connection.is_open:
                if self.auto_reconnect:
                    self.get_logger().warn('Serial bağlantı kapalı, yeniden bağlanılıyor...')
                    self.serial_connection.close()
                    self.serial_connection = None
                    self.connect_to_arduino()
                return
            
            # Arduino'ya ping gönder
            self.serial_connection.write(b"STATUS\n")
            
        except Exception as e:
            if self.auto_reconnect:
                self.get_logger().warn(f'Bağlantı hatası: {str(e)}, yeniden bağlanılıyor...')
                try:
                    self.serial_connection.close()
                except:
                    pass
                self.serial_connection = None
                self.connect_to_arduino()

    def serial_reader(self):
        """Arduino'dan gelen mesajları oku"""
        while rclpy.ok() and self.serial_connection:
            try:
                if self.serial_connection.in_waiting > 0:
                    line = self.serial_connection.readline().decode().strip()
                    if line:
                        self.parse_sadek_message(line)
            except Exception as e:
                self.get_logger().error(f'Serial read error: {str(e)}')
                time.sleep(0.1)

    def parse_sadek_message(self, message):
        """SADEK Arduino mesajlarını parse et"""
        if message.startswith("STATUS:"):
            # STATUS: left_pwm=120, right_pwm=125, m1=120, m3=118, m4=122, m6=120
            self.status_pub.publish(String(data=message))
            
            # Parse individual values
            parts = message.replace("STATUS: ", "").split(", ")
            for part in parts:
                if "left_pwm=" in part:
                    left_pwm = int(part.split("=")[1])
                    self.current_speed = left_pwm  # Sol PWM'i ana hız olarak kullan
                elif "right_pwm=" in part:
                    right_pwm = int(part.split("=")[1])
                elif "m1=" in part:
                    self.motor_speeds['m1'] = int(part.split("=")[1])
                elif "m3=" in part:
                    self.motor_speeds['m3'] = int(part.split("=")[1])
                elif "m4=" in part:
                    self.motor_speeds['m4'] = int(part.split("=")[1])
                elif "m6=" in part:
                    self.motor_speeds['m6'] = int(part.split("=")[1])
            
            # Motor hızlarını yayınla
            motor_speeds_str = f"m1:{self.motor_speeds['m1']}, m3:{self.motor_speeds['m3']}, " \
                              f"m4:{self.motor_speeds['m4']}, m6:{self.motor_speeds['m6']}"
            self.wheel_speeds_pub.publish(String(data=motor_speeds_str))
                    
        elif message.startswith("CMD_ACK:"):
            self.get_logger().debug(f'SADEK Arduino ACK: {message}')
        elif message.startswith("TANK_ACK:"):
            self.get_logger().debug(f'SADEK Tank Drive ACK: {message}')
        elif message.startswith("LEFT_PWM:"):
            left_pwm = int(message.split(":")[1])
            self.get_logger().info(f'SADEK Left PWM set to: {left_pwm}')
        elif message.startswith("RIGHT_PWM:"):
            right_pwm = int(message.split(":")[1])
            self.get_logger().info(f'SADEK Right PWM set to: {right_pwm}')
        elif message.startswith("ERROR:"):
            self.get_logger().warn(f'SADEK Arduino Error: {message}')
        else:
            self.get_logger().info(f'SADEK Arduino: {message}')

    def destroy_node(self):
        """Node kapanırken temizlik yap"""
        if self.serial_connection:
            # Son komut olarak dur
            self.send_tank_drive_command(0, 0)
            time.sleep(0.1)
            self.serial_connection.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    
    try:
        node = SADEKSerialController()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
