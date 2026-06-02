from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, ExecuteProcess, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.substitutions import FindPackageShare
from launch.substitutions import PathJoinSubstitution


def generate_launch_description():
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("sadek_description"),
                "launch",
                "gazebo.launch.py"
            ])
        )
    )

    load_joint_state_broadcaster = TimerAction(
        period=15.0,
        actions=[
            ExecuteProcess(
                cmd=[
                    "ros2", "control", "load_controller",
                    "--set-state", "active",
                    "joint_state_broadcaster"
                ],
                output="screen"
            )
        ]
    )

    load_velocity_controller = TimerAction(
        period=20.0,
        actions=[
            ExecuteProcess(
                cmd=[
                    "ros2", "control", "load_controller",
                    "--set-state", "active",
                    "velocity_controller"
                ],
                output="screen"
            )
        ]
    )

    return LaunchDescription([
        gazebo_launch,
        load_joint_state_broadcaster,
        load_velocity_controller
    ])