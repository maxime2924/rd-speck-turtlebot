#!/usr/bin/env python3
import math, rospy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan

STOP_DIST = 0.25               # m : distance d'arret
HALF_ANGLE = math.radians(30)  # secteur surveille : +/- 30 degres devant
SCAN_TIMEOUT = 0.5             # s sans lidar -> arret
CMD_TIMEOUT = 0.5              # s sans ordre -> arret

rospy.init_node("safety_stop")
pub = rospy.Publisher("/cmd_vel", Twist, queue_size=1)
st = {"blocked": True, "scan_t": None, "dmin": float("inf"), "cmd_t": None}

def scan_cb(s):
    best = float("inf")
    for i, r in enumerate(s.ranges):
        a = s.angle_min + i * s.angle_increment
        a = math.atan2(math.sin(a), math.cos(a))
        if abs(a) <= HALF_ANGLE and 0.05 < r < float("inf"):
            best = min(best, r)
    st["dmin"] = best
    st["blocked"] = best < STOP_DIST or best == float("inf")
    st["scan_t"] = rospy.Time.now()
    rospy.loginfo_throttle(1.0, "obstacle devant : %.2f m" % best)

def cmd_cb(c):
    st["cmd_t"] = rospy.Time.now()
    t = st["scan_t"]
    if t is None or (rospy.Time.now() - t).to_sec() > SCAN_TIMEOUT:
        rospy.logwarn_throttle(1.0, "ARRET : pas de donnees lidar")
        pub.publish(Twist())
    elif st["blocked"]:
        rospy.logwarn_throttle(1.0, "ARRET : obstacle a %.2f m" % st["dmin"])
        pub.publish(Twist())
    else:
        pub.publish(c)

def watchdog(_):
    t = st["cmd_t"]
    if t is None or (rospy.Time.now() - t).to_sec() > CMD_TIMEOUT:
        pub.publish(Twist())

rospy.Subscriber("/scan", LaserScan, scan_cb, queue_size=1)
rospy.Subscriber("/cmd_vel_raw", Twist, cmd_cb, queue_size=1)
rospy.Timer(rospy.Duration(0.1), watchdog)
rospy.on_shutdown(lambda: pub.publish(Twist()))
rospy.spin()
