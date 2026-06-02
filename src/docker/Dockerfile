FROM osrf/ros:humble-desktop

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-c"]

# Temel araçlar + ROS build araçları
RUN apt-get update && apt-get install -y \
    ros-humble-xacro \
ros-humble-joint-state-publisher \
ros-humble-joint-state-publisher-gui \
ros-humble-laser-filters \
ros-humble-slam-toolbox \
ros-humble-controller-manager \
ros-humble-joint-state-broadcaster \
ros-humble-ros2-controllers \
ros-humble-diff-drive-controller \
ros-humble-ackermann-steering-controller \
ros-humble-gazebo-ros2-control \
ros-humble-navigation2 \
ros-humble-nav2-bringup \
    git curl nano \
    build-essential cmake pkg-config \
    python3-pip \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-vcstool \
    && rm -rf /var/lib/apt/lists/*

# rosdep init/update (zaten init'liyse hata vermesin)
RUN rosdep init || true
RUN rosdep update

WORKDIR /ws

# otomatik source
RUN echo "source /opt/ros/humble/setup.bash" >> /root/.bashrc

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["bash"]