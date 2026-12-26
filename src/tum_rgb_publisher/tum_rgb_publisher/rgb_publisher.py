import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image
from cv_bridge import CvBridge

import cv2
import os


class TumRGBPublisher(Node):

    def __init__(self):
        super().__init__('tum_rgb_publisher')

        self.publisher_ = self.create_publisher(
            Image,
            '/camera/rgb',
            10
        )

        self.bridge = CvBridge()

        self.declare_parameter('dataset_path', '')
        dataset_path = self.get_parameter('dataset_path').value
        if not dataset_path:
            raise ValueError('Set dataset_path to the extracted Freiburg1/desk directory')
        dataset_path = os.path.expanduser(dataset_path)

        rgb_txt = os.path.join(dataset_path, 'rgb.txt')

        self.image_paths = []

        with open(rgb_txt, 'r') as f:
            lines = f.readlines()

        for line in lines:
            if line.startswith('#'):
                continue

            parts = line.strip().split()

            if len(parts) < 2:
                continue

            image_file = os.path.join(dataset_path, parts[1])
            self.image_paths.append(image_file)

        self.index = 0

        self.timer = self.create_timer(
            0.1,
            self.publish_image
        )

        self.get_logger().info(
            f'Loaded {len(self.image_paths)} images'
        )

    def publish_image(self):

        if self.index >= len(self.image_paths):
            self.get_logger().info('Finished publishing dataset')
            return

        image_path = self.image_paths[self.index]

        frame = cv2.imread(image_path)

        if frame is None:
            self.get_logger().warning(f'Failed to load {image_path}')
            self.index += 1
            return

        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')

        self.publisher_.publish(msg)

        self.get_logger().info(f'Published frame {self.index}')

        self.index += 1


def main(args=None):

    rclpy.init(args=args)

    node = TumRGBPublisher()

    rclpy.spin(node)

    node.destroy_node()

    rclpy.shutdown()


if __name__ == '__main__':
    main()
