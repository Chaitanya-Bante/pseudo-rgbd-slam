import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image
from cv_bridge import CvBridge

import cv2
import torch
import time
import numpy as np


class MiDaSDepthNode(Node):

    def __init__(self):

        super().__init__('midas_depth_node')

        self.bridge = CvBridge()

        self.depth_pub = self.create_publisher(
            Image,
            '/camera/depth',
            10
        )

        self.rgb_sub = self.create_subscription(
            Image,
            '/camera/rgb',
            self.image_callback,
            10
        )

        self.get_logger().info('Loading MiDaS Small model...')

        self.device = torch.device('cpu')

        self.model = torch.hub.load(
            'intel-isl/MiDaS',
            'MiDaS_small'
        )

        self.model.to(self.device)
        self.model.eval()

        self.transforms = torch.hub.load(
            'intel-isl/MiDaS',
            'transforms'
        )

        self.transform = self.transforms.small_transform

        self.prev_time = time.time()

        self.get_logger().info('MiDaS Depth Node Started')

    def image_callback(self, msg):

        frame = self.bridge.imgmsg_to_cv2(
            msg,
            desired_encoding='bgr8'
        )

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        input_batch = self.transform(rgb).to(self.device)

        with torch.no_grad():

            prediction = self.model(input_batch)

            prediction = torch.nn.functional.interpolate(
                prediction.unsqueeze(1),
                size=rgb.shape[:2],
                mode='bicubic',
                align_corners=False
            ).squeeze()

        depth = prediction.cpu().numpy()

        #depth_normalized = cv2.normalize(
        #    depth,
        #    None,
        #    0,
        #    255,
        #    cv2.NORM_MINMAX,
        #    cv2.CV_8U
        #)

        depth = depth.astype(np.float32)

        depth = depth * 800.0

        depth_msg = self.bridge.cv2_to_imgmsg(
            depth,
            encoding='32FC1'
        )

        depth_msg.header = msg.header

        self.depth_pub.publish(depth_msg)

        current_time = time.time()

        fps = 1 / (current_time - self.prev_time)

        self.prev_time = current_time

        self.get_logger().info(
            f'Depth FPS: {fps:.2f}'
        )


def main(args=None):

    rclpy.init(args=args)

    node = MiDaSDepthNode()

    rclpy.spin(node)

    node.destroy_node()

    rclpy.shutdown()


if __name__ == '__main__':
    main()
