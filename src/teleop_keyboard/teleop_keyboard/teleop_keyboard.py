#!/usr/bin/env python3

import sys
import termios
import tty
import select
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray


def get_key(timeout=0.1):
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        rlist, _, _ = select.select([sys.stdin], [], [], timeout)
        if rlist:
            key = sys.stdin.read(1)
        else:
            key = ''
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return key


class TeleopKeyboard(Node):
    def __init__(self):
        super().__init__('teleop_keyboard')

        self.publisher = self.create_publisher(
            Float64MultiArray,
            '/velocity_controller/commands',
            10
        )

        self.speed = 2.0
        self.current_command = [0.0, 0.0, 0.0, 0.0]

        self.timer = self.create_timer(0.1, self.publish_command)

    def publish_command(self):
        msg = Float64MultiArray()
        msg.data = self.current_command
        self.publisher.publish(msg)


def main():
    rclpy.init()
    node = TeleopKeyboard()

    print("""
Kontroller:
w -> ileri
s -> geri
a -> sola dön
d -> sağa dön
space -> dur
q -> çık
""")

    try:
        while rclpy.ok():
            key = get_key()

            if key == 'w':
                print("ileri")
                node.current_command = [2.0, 2.0, 2.0, 2.0]

            elif key == 's':
                print("geri")
                node.current_command = [-2.0, -2.0, -2.0, -2.0]

            elif key == 'a':
                print("sola don")
                node.current_command = [-2.0, -2.0, 2.0, 2.0]

            elif key == 'd':
                print("saga don")
                node.current_command = [2.0, 2.0, -2.0, -2.0]

            elif key == ' ':
                print("dur")
                node.current_command = [0.0, 0.0, 0.0, 0.0]

            elif key == 'q':
                node.current_command = [0.0, 0.0, 0.0, 0.0]
                break

            rclpy.spin_once(node, timeout_sec=0.01)

    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
