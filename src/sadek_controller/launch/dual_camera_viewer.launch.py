from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    zed_topic_arg = DeclareLaunchArgument(
        'zed_topic', default_value='/zed/zed_node/rgb_raw'
    )
    usb_topic_arg = DeclareLaunchArgument(
        'usb_topic', default_value='/usb_camera/image_raw'
    )
    resize_height_arg = DeclareLaunchArgument(
        'resize_height', default_value='480'
    )
    usb_use_opencv_arg = DeclareLaunchArgument(
        'usb_use_opencv', default_value='false'
    )
    usb_device_index_arg = DeclareLaunchArgument(
        'usb_device_index', default_value='0'
    )
    usb_width_arg = DeclareLaunchArgument(
        'usb_width', default_value='640'
    )
    usb_height_arg = DeclareLaunchArgument(
        'usb_height', default_value='480'
    )
    zed_enabled_arg = DeclareLaunchArgument(
        'zed_enabled', default_value='true'
    )
    crosshair_offset_x_cm_arg = DeclareLaunchArgument(
        'crosshair_offset_x_cm', default_value='0.0'
    )
    crosshair_offset_y_cm_arg = DeclareLaunchArgument(
        'crosshair_offset_y_cm', default_value='0.0'
    )
    pixels_per_cm_arg = DeclareLaunchArgument(
        'pixels_per_cm', default_value='10.0'
    )

    viewer_node = Node(
        package='sadek_controller',
        executable='dual_camera_viewer',
        name='dual_camera_viewer',
        output='screen',
        parameters=[
            {
                'zed_topic': LaunchConfiguration('zed_topic'),
                'usb_topic': LaunchConfiguration('usb_topic'),
                'resize_height': LaunchConfiguration('resize_height'),
                'usb_use_opencv': LaunchConfiguration('usb_use_opencv'),
                'usb_device_index': LaunchConfiguration('usb_device_index'),
                'usb_width': LaunchConfiguration('usb_width'),
                'usb_height': LaunchConfiguration('usb_height'),
                'zed_enabled': LaunchConfiguration('zed_enabled'),
                'crosshair_offset_x_cm': LaunchConfiguration('crosshair_offset_x_cm'),
                'crosshair_offset_y_cm': LaunchConfiguration('crosshair_offset_y_cm'),
                'pixels_per_cm': LaunchConfiguration('pixels_per_cm'),
            }
        ],
    )

    return LaunchDescription([
        zed_topic_arg,
        usb_topic_arg,
        resize_height_arg,
        usb_use_opencv_arg,
        usb_device_index_arg,
        usb_width_arg,
        usb_height_arg,
        zed_enabled_arg,
        crosshair_offset_x_cm_arg,
        crosshair_offset_y_cm_arg,
        pixels_per_cm_arg,
        viewer_node,
    ])


