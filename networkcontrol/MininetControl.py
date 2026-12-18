import os
import subprocess
import time
import threading
import sys
import queue
import signal
from pathlib import Path

class MininetIn(threading.Thread):
    def __init__(self,traget,process):
        self.process = process
        self.traget = traget
        self.process_alive = True
        super(MininetIn,self).__init__()

    def run(self):
        idleLoops=0 
        while self.process_alive == True:
            self.traget(self.process,idleLoops)
            idleLoops += 1
            time.sleep(0.01)

    def stop(self):
        self.process_alive = False 

class MininetRunner:
    def __init__(
        self,
        ip,
        port,
        topo_file,
        topology_name="mytopo",
        mininet_executable="mn",
        privilege_command=("sudo", "-n"),
    ):
        self.process = None
        self.q_out = queue.Queue()
        self.q_in = queue.Queue()
        self.finish_flag = False
        self.stopped_event = threading.Event()
        self.before_test = False
        self.after_test = False
        self.ip = ip
        self.port = port
        self.topo_file = topo_file
        self.topology_name = topology_name
        self.mininet_executable = str(mininet_executable)
        self.privilege_command = tuple(privilege_command)
        if not self.mininet_executable:
            raise ValueError("Mininet executable must not be empty")
        self.topology_path = (Path(__file__).resolve().parents[1] / "topology" / topo_file).resolve()
        if self.topology_path.parent != (Path(__file__).resolve().parents[1] / "topology").resolve():
            raise ValueError("topology file must be inside the topology directory")
        if not self.topology_path.is_file():
            raise FileNotFoundError("topology file does not exist: {}".format(self.topology_path))
        port_number = int(port)
        if not 1 <= port_number <= 65535:
            raise ValueError("controller port must be in [1, 65535]")
        self.port = str(port_number)


    def enqueue_stream(self, stream, queue, type):
        for line in iter(stream.readline,b''):
            # Mininet/OVS diagnostics can contain arbitrary packet bytes.  They
            # must not kill the stream-draining thread during topology startup.
            queue.put(str(type) + line.decode('utf-8', errors='replace'))
        stream.close()
    
    def consoleLoop(self,process,idleLoops):
        if not self.q_out.empty():
            line = self.q_out.get()
            sys.stdout.write(line[1:])
            sys.stdout.flush()

    def build_mininet_command(self):
        return list(self.privilege_command) + [
            self.mininet_executable,
            "--switch",
            "ovs,protocols=OpenFlow13",
            "--mac",
            "--controller",
            "remote,ip={},port={}".format(self.ip, self.port),
            "--custom",
            str(self.topology_path),
            "--topo",
            self.topology_name,
        ]

    def run_mininet_process(self):
        command = self.build_mininet_command()
        self.process = subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                        start_new_session=True,close_fds=True)
        self.stdout_thread = threading.Thread(
            target=self.enqueue_stream,
            args=(self.process.stdout, self.q_out, 1),
            name="mininet_stdout",
            daemon=True,
        )
        self.stderr_thread = threading.Thread(
            target=self.enqueue_stream,
            args=(self.process.stderr, self.q_out, 2),
            name="mininet_stderr",
            daemon=True,
        )
        self.stdout_thread.start()
        self.stderr_thread.start()
        self.mininetin = MininetIn(self.consoleLoop,self.process)
        self.mininetin.setName("set_miminet_in")
        self.mininetin.setDaemon(True)
        self.mininetin.start()

    def operate_mininet_cli_process(self):
        while True:
            time.sleep(0.1)
            if self.before_test == True:
                inputCmd = " dpctl dump-flows -O OpenFlow13"+'\n'
                self.process.stdin.write(inputCmd.encode('utf-8'))
                self.process.stdin.flush()
            if self.after_test == True:
                inputCmd = " dpctl dump-flows -O OpenFlow13"+'\n'
                self.process.stdin.write(inputCmd.encode('utf-8'))
                self.process.stdin.flush()
            if self.before_test == True and self.after_test == True:
                break

    def stop_mininet_process(self):
        while True:
            time.sleep(0.1)
            if self.finish_flag == True:
                self.mininetin.stop()
                self.mininetin.join(timeout=2)
                if self.process.poll() is None:
                    self.signal_process_group(signal.SIGTERM)
                    try:
                        self.process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        self.signal_process_group(signal.SIGKILL)
                        self.process.wait(timeout=5)
                self.finish_flag = False
                self.stopped_event.set()
                break

    def signal_process_group(self, sig):
        """Signal the sudo-owned Mininet process group without a shell."""
        try:
            os.killpg(self.process.pid, sig)
            return
        except PermissionError:
            if not self.privilege_command:
                raise
        command = list(self.privilege_command) + [
            "/usr/bin/kill",
            "-{}".format(int(sig)),
            "--",
            str(-self.process.pid),
        ]
        completed = subprocess.run(
            command,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                "cannot signal Mininet process group {}: {}".format(
                    self.process.pid, completed.stderr.strip()
                )
            )

    def mininet_control(self):
        self.tstart =  threading.Thread(target=self.run_mininet_process,name="run_mininet")
        self.tstop = threading.Thread(target=self.stop_mininet_process,name="stop_mininet")
        self.tstart.setDaemon(True)
        self.tstart.start()
        self.tstop.start()

    def set_finish_flag(self):
        self.finish_flag = True

    def wait_for_stop(self, timeout_seconds=15):
        """Wait until the Mininet process group has exited after a stop request."""
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if not self.stopped_event.wait(timeout=timeout_seconds):
            return False
        if self.process is not None and self.process.poll() is None:
            return False
        return True

    def set_before_test(self):
        self.before_test = True

    def set_after_test(self):
        self.after_test = True
    

q_out = queue.Queue()
q_in = queue.Queue()
global process

""" restore std output & std error output into queue q"""
def enqueue_stream(stream, queue, type):
    for line in iter(stream.readline,b''):
        queue.put(str(type) + line.decode('utf-8'))
    stream.close()

"""show the output of mininet """
def consoleLoop(process):
    idleLoops=0
    while True:
        if not q_out.empty():
            line = q_out.get()
            sys.stdout.write(line[1:])
            sys.stdout.flush()
        else:
            time.sleep(0.01)
            if idleLoops >= 5:
                idleLoops = 0
                inputCmd = input('mininet>')+'\n'
                q_in.put(inputCmd)
                if "exit"+'\n' == inputCmd:
                    break
                process.stdin.write(inputCmd.encode('utf-8'))
                process.stdin.flush()
                continue
            idleLoops += 1

def run_mininet_process():
    command = 'sudo mn --switch ovs,protocols=OpenFlow13 --mac --controller remote,ip=172.17.0.2,port=6653 --custom /home/zc/mininet/custom/sametopo2.py --topo mytopo'
    global process
    process = subprocess.Popen(command,shell=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)

    threadout = threading.Thread(target=enqueue_stream,args=(process.stdout,q_out,1))
    threaderr = threading.Thread(target=enqueue_stream,args=(process.stderr,q_out,2))
    threadin = threading.Thread(target=consoleLoop,args=(process,))
    threadout.setDaemon(True)
    threaderr.setDaemon(True)
    threadin.setDaemon(True)

    threadout.start()
    threaderr.start()
    threadin.start()
    threadin.join()

def operate_mininet_cli():
    global process
    time.sleep(10)
    inputCmd = "dpctl dump-flows -O OpenFlow13"
    process.stdin.write(inputCmd.encode('utf-8'))
    process.stdin.flush()
    time.sleep(10)
    inputCmd = "dpctl dump-flows -O OpenFlow13"
    process.stdin.write(inputCmd.encode('utf-8'))
    process.stdin.flush()

def stop_mininet_process():
    time.sleep(30)
    global process
    process.kill()
    process.wait()



if __name__ == "__main__":

    threadstart =  threading.Thread(target=run_mininet_process,name="run_mininet")
    threadoperatecli = threading.Thread(target=operate_mininet_cli)
    threadstop = threading.Thread(target=stop_mininet_process,name="stop_mininet")
    threadstart.setDaemon(True)
    threadoperatecli.setDaemon(True)
    threadstop.setDaemon(True)

    threadstart.start()
    threadoperatecli.start()
    threadstop.start()

    threadstop.join()
