from setuptools import find_packages, setup

package_name = 'tum_rgb_publisher'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/pseudo_rgbd.launch.py']),
        ('share/' + package_name + '/config', ['config/fr1_desk_demo.yaml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='chaitu',
    maintainer_email='161552420+Chaitanya-Bante@users.noreply.github.com',
    description='TUM RGB replay and MiDaS relative depth for ORB-SLAM3',
    license='See repository notices',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'rgb_publisher = tum_rgb_publisher.rgb_publisher:main',
            'midas_depth_node = tum_rgb_publisher.midas_depth_node:main',
        ],
    },
)
