from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution, LaunchConfiguration
import os
import xacro
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    share_dir = get_package_share_directory('sadek_description')
    xacro_file = os.path.join(share_dir, 'urdf', 'sadek.xacro')
    robot_urdf = xacro.process_file(xacro_file).toxml()

    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{'robot_description': robot_urdf, 'use_sim_time': True}]
    )

    world_arg = DeclareLaunchArgument(
        'world', default_value='sadek_parkur.world', 
        description='World file name'
    )

    # THIS STARTS THE GUI
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py'])
        ]),
        launch_arguments={'gz_args': ['-r ', PathJoinSubstitution([FindPackageShare('sadek_description'), 'world', LaunchConfiguration('world')]) ]}.items()
    )

    # THIS SPAWNS THE ROBOT
    urdf_spawn_node = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-name', 'sadek', '-topic', 'robot_description', '-x', '10.29', '-y', '-11.36', '-z', '3.5', '-Y', '-3.14'],
        output='screen'
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        parameters=[{'use_sim_time': True}],
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock',
            '/scan@sensor_msgs/msg/LaserScan[ignition.msgs.LaserScan',
            '/sadek/camera/color/image_raw@sensor_msgs/msg/Image[ignition.msgs.Image',
            '/sadek/camera/depth/image_raw@sensor_msgs/msg/Image[ignition.msgs.Image'
        ],
        output='screen'
    )
    
    env_node = SetEnvironmentVariable(
        name='IGN_GAZEBO_RESOURCE_PATH',
        value=[os.path.join(share_dir, '..'), ':', os.path.expanduser('~/.gazebo/models')]
    )

    # CRITICAL: All these must be in this list to run
    return LaunchDescription([
        env_node,
        world_arg,
        robot_state_publisher_node,
        gazebo,           # <--- restored
        urdf_spawn_node,  # <--- restored
        bridge,
    ])