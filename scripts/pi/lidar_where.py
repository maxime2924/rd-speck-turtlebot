#!/usr/bin/env python3
import math, rospy
from sensor_msgs.msg import LaserScan
def cb(s):
    best, ang = float("inf"), None
    for i, r in enumerate(s.ranges):
        if 0.05 < r < best:
            best = r
            ang = math.degrees(s.angle_min + i * s.angle_increment)
    if ang is not None:
        ang = (ang + 180) % 360 - 180
        rospy.loginfo_throttle(0.5, "plus proche : %.2f m a %+.0f deg" % (best, ang))
rospy.init_node("lidar_where")
rospy.Subscriber("/scan", LaserScan, cb, queue_size=1)
rospy.spin()
