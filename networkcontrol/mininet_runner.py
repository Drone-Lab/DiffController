from MininetControl import MininetRunner
import time 
import threading

class MininetControl(threading.Thread):
    def __init__(
        self,
        ip,
        port,
        topology,
        topology_name="mytopo",
        mininet_executable="mn",
        privilege_command=("sudo", "-n"),
    ):
        super(MininetControl,self).__init__()
        self.ip = ip
        self.port = port
        self.topology = topology
        self.topology_name = topology_name
        self.mininet_executable = mininet_executable
        self.privilege_command = privilege_command
        
    def run(self): 
        self.mininetrunner = MininetRunner(
            self.ip,
            self.port,
            self.topology,
            self.topology_name,
            self.mininet_executable,
            self.privilege_command,
        )
        self.mininetrunner.mininet_control()

    def restart(self):
        self.mininetrunner = MininetRunner(
            self.ip,
            self.port,
            self.topology,
            self.topology_name,
            self.mininet_executable,
            self.privilege_command,
        )
        self.mininetrunner.mininet_control()

    def stop(self):
        self.mininetrunner.set_finish_flag()

    def wait_for_stop(self, timeout_seconds=15):
        """Wait for the active MininetRunner to release its process group."""
        runner = getattr(self, "mininetrunner", None)
        if runner is None:
            return True
        return runner.wait_for_stop(timeout_seconds)

def MNControl(ip,port,topology):
    mininetrunner = MininetRunner(ip,port,topology)
    mininetrunner.mininet_control()
    time.sleep(20)
    mininetrunner.set_finish_flag()

def mncontrol(ip,port,topology):
    mininetrunner = MininetRunner(ip,port,topology)
    mininetrunner.mininet_control()
    time.sleep(20)
