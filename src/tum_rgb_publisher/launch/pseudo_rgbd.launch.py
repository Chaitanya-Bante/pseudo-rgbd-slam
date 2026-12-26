from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    settings = PathJoinSubstitution([
        FindPackageShare('tum_rgb_publisher'), 'config', 'fr1_desk_demo.yaml',
    ])
    return LaunchDescription([
        DeclareLaunchArgument('vocabulary', description='Path to extracted ORBvoc.txt'),
        Node(
            package='orbslam3',
            executable='rgbd',
            name='rgbd',
            output='screen',
            arguments=[LaunchConfiguration('vocabulary'), settings, 'false'],
        ),
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='base_to_camera_tf',
            arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'camera_link'],
        ),
    ])
