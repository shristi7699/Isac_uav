import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import subprocess, math, re

class RadarNode(Node):
    def __init__(self):
        super().__init__('radar_node')
        self.pub = self.create_publisher(String, 'radar_detection', 10)
        self.timer = self.create_timer(1.0, self.detect)

    def get_pose_snapshot(self):
        result = subprocess.run(
            ["gz", "topic", "-e", "-n", "1", "-t", "/world/default/dynamic_pose/info"],
            capture_output=True, text=True, timeout=3
        )
        output = result.stdout
        poses = {}
        blocks = re.findall(r'name:\s*"([^"]+)".*?position\s*\{([^}]*)\}', output, re.DOTALL)
        for name, pos_block in blocks:
            if name not in ("x500_0", "box"):
                continue
            x_m = re.search(r'x:\s*(-?[\d.eE+-]+)', pos_block)
            y_m = re.search(r'y:\s*(-?[\d.eE+-]+)', pos_block)
            z_m = re.search(r'z:\s*(-?[\d.eE+-]+)', pos_block)
            x = float(x_m.group(1)) if x_m else 0.0
            y = float(y_m.group(1)) if y_m else 0.0
            z = float(z_m.group(1)) if z_m else 0.0
            poses[name] = (x, y, z)
        return poses

    def detect(self):
        try:
            poses = self.get_pose_snapshot()
            if "x500_0" in poses and "box" in poses:
                d, b = poses["x500_0"], poses["box"]
                distance = math.sqrt((d[0]-b[0])**2 + (d[1]-b[1])**2 + (d[2]-b[2])**2)
                msg = String()
                msg.data = (
                    f"OBJECT DETECTED | Range={distance:.2f} m | "
                    f"Drone=({d[0]:.2f},{d[1]:.2f},{d[2]:.2f})"
                )
                self.pub.publish(msg)
                self.get_logger().info(msg.data)
            else:
                self.get_logger().warn("Waiting for drone/box pose data...")
        except Exception as e:
            self.get_logger().warn(f"Pose read failed: {e}")


def main(args=None):
    rclpy.init(args=args)
    node = RadarNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
