# Pseudo RGB-D SLAM with MiDaS and ORB-SLAM3

I built a ROS 2 pipeline that feeds monocular depth predictions into ORB-SLAM3 in RGB-D mode. The pipeline replays only the RGB images from TUM Freiburg1/desk, runs MiDaS Small on the CPU, and builds a sparse map and keyframe trajectory.

[![Demo preview showing the tracked RGB frame, predicted depth, and ORB-SLAM3 sparse map](docs/demo-preview.jpg)](https://github.com/Chaitanya-Bante/pseudo-rgbd-slam/releases/download/v1.0.0/pseudo-rgbd-slam-demo.mp4)

[Watch the demo on LinkedIn](https://www.linkedin.com/posts/chaitanya-bante_robotics-ros2-slam-activity-7482263821148155904-WRz5) · [Download the demo MP4](https://github.com/Chaitanya-Bante/pseudo-rgbd-slam/releases/tag/v1.0.0)

## How it works

```text
TUM fr1/desk RGB replay ── /camera/rgb ──┬─────────────────────► ORB-SLAM3 RGB-D
                                        └─► MiDaS Small ─────►        │
                                             /camera/depth          sparse map,
                                                                 keyframe trajectory
```

| Node | Role |
| --- | --- |
| `rgb_publisher` | Replays RGB images as `bgr8` at a nominal 10 Hz. |
| `midas_depth_node` | Runs CPU inference, resizes the relative prediction to the RGB resolution, and publishes scaled `32FC1` values with the input header. |
| `orbslam3/rgbd` | Pairs the two streams through the wrapper's approximate-time synchronizer, estimates pose, and updates the sparse map. |

## Verified run

On the Ubuntu 22.04 / ROS 2 Humble development machine, the RGB publisher replayed all **613 frames** and MiDaS processed **613 callbacks**. ORB-SLAM3 initialized a sparse map and exited cleanly after writing **269 keyframe poses**. These counts describe one run. The run measured frame and pose counts.

MiDaS Small supplies relative depth scores. A fixed multiplier of 800 and ORB-SLAM3's configured `DepthMapFactor` of 1000 are implementation parameters. Metric scale remains uncalibrated. The demo trajectory has a repeated timestamp because the replay node leaves the RGB timestamp unset. Dataset timestamp propagation, depth calibration, and ATE/RPE evaluation are future work.

## Build and run

Use Ubuntu 22.04 with ROS 2 Humble, Colcon, a C++ toolchain, system OpenCV 4.5.x, Eigen, Boost serialization, OpenSSL, Pangolin, and a discoverable Sophus CMake package. Use Python 3.10 with ROS `rclpy`, `cv_bridge`, CPU PyTorch, compatible torchvision, timm, and NumPy 1.x in the interpreter that will run the Python nodes. Keep OpenCV/cv_bridge and NumPy compatible. PyTorch Hub loads MiDaS Small and its transforms at startup and needs access to the model on first use.

The instructions below assemble the pinned upstream sources. The verified development run used the existing Humble underlay and a rebuilt dataset-only ORB-SLAM3 library. A fresh machine build has not been validated. The published launch and dataset parameter were smoke-tested against that build.

### 1. Build the ORB-SLAM3 core

From the root of this repository, clone the core into a fresh `~/ORB_SLAM3` checkout. If you already have a checkout there, use a separate environment to avoid modifying it.

```bash
git clone https://github.com/Robo-Dude/ORBSLAM3_Ubuntu24.04.git "$HOME/ORB_SLAM3"
git -C "$HOME/ORB_SLAM3" checkout --detach cee6207f03d76c1c12cbdc0b2c1667d1b55ede31
git -C "$HOME/ORB_SLAM3" apply "$PWD/patches/core-system-opencv.patch" "$PWD/patches/viewer-shutdown.patch"

for dependency in DBoW2 g2o Sophus; do
  cmake -S "$HOME/ORB_SLAM3/Thirdparty/$dependency" \
    -B "$HOME/ORB_SLAM3/Thirdparty/$dependency/build" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$HOME/ORB_SLAM3/Thirdparty/$dependency/build" --parallel 2
done

cmake -S "$HOME/ORB_SLAM3" -B "$HOME/ORB_SLAM3/build" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_DISABLE_FIND_PACKAGE_realsense2=ON
cmake --build "$HOME/ORB_SLAM3/build" --target ORB_SLAM3 --parallel 2
tar -xf "$HOME/ORB_SLAM3/Vocabulary/ORBvoc.txt.tar.gz" -C "$HOME/ORB_SLAM3/Vocabulary"
```

The dataset-only build skips the RealSense SDK. The shutdown patch stops and joins the Pangolin viewer thread before the application exits.

### 2. Build the ROS 2 packages

```bash
git clone https://github.com/Robo-Dude/ROS2_ORB-SLAM3_Odometry.git src/ROS2_ORB-SLAM3_Odometry
git -C src/ROS2_ORB-SLAM3_Odometry checkout --detach 73a68a2343badeb8a2f402a88932eee89b34a482
git -C src/ROS2_ORB-SLAM3_Odometry apply "$PWD/patches/wrapper-core-location.patch"

source /opt/ros/humble/setup.bash
colcon build --base-paths src/tum_rgb_publisher src/ROS2_ORB-SLAM3_Odometry/orbslam3_ros2 \
  --packages-select orbslam3 tum_rgb_publisher
```

Download and extract Freiburg1/desk from the [TUM RGB-D benchmark](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download). The configured directory must contain `rgb.txt` and the `rgb/` frames.

### 3. Replay the dataset

Source `/opt/ros/humble/setup.bash` and this workspace's `install/setup.bash` in each terminal. Run these in order, one per terminal. Start SLAM from a fresh output directory because its keyframe trajectory is written to the working directory at shutdown.

```bash
ros2 launch tum_rgb_publisher pseudo_rgbd.launch.py vocabulary:="$HOME/ORB_SLAM3/Vocabulary/ORBvoc.txt"
ros2 run tum_rgb_publisher midas_depth_node
ros2 run tum_rgb_publisher rgb_publisher --ros-args -p dataset_path:=/absolute/path/to/rgbd_dataset_freiburg1_desk
```

Wait for `MiDaS Depth Node Started` before starting RGB replay. After `Finished publishing dataset`, stop the SLAM launch with Ctrl-C to save `KeyFrameTrajectory.txt`. Stop the publisher and depth node separately.

See [upstream credits and dataset attribution](NOTICE.md).
