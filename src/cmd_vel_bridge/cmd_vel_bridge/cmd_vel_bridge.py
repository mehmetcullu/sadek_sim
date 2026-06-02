import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float64MultiArray


class CmdVelBridge(Node):

    def __init__(self):
        super().__init__('cmd_vel_bridge')

        self.subscription = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10)

        self.publisher = self.create_publisher(
            Float64MultiArray,
            '/velocity_controller/commands',
            10)

        self.get_logger().info("cmd_vel_bridge node started.")

    def cmd_vel_callback(self, msg):
        linear = msg.linear.x
        angular = msg.angular.z

        SPEED = 3.0

        left = (linear - angular) * SPEED
        right = (linear + angular) * SPEED

        cmd = Float64MultiArray()
        cmd.data = [left, left, left, right, right, right]

        self.publisher.publish(cmd)

        self.get_logger().info(
            f"cmd_vel received: linear={linear:.2f}, angular={angular:.2f} | left={left:.2f}, right={right:.2f}"
        )


def main(args=None):
    rclpy.init(args=args)
    node = CmdVelBridge()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
