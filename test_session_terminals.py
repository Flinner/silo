"""Check that a held session follows the terminal used last: real holder, attach and ptys, but no account or agent."""
import fcntl, importlib.machinery, importlib.util, os, pty, shutil, signal, struct, sys, tempfile, termios, time
from pathlib import Path

PROGRAM = r"""
import fcntl, os, signal, struct, sys, termios, tty
log = os.open(sys.argv[1], os.O_WRONLY | os.O_APPEND | os.O_CREAT)
def size(*_):
    os.write(log, b"size %dx%d\n" % struct.unpack("HHHH", fcntl.ioctl(0, termios.TIOCGWINSZ, b"\0" * 8))[:2])
signal.signal(signal.SIGWINCH, size)
tty.setraw(0)
os.write(log, b"ready\n")
while True:
    os.write(log, b"input %r\n" % os.read(0, 4096))
"""
RESIZE_POLL = 0.3      # a bit over the 0.2s in which attach passes on a window resize

# what terminals send by themselves; none of it may make a background terminal the active one
PASSIVE = [b"\x1b[12;40R", b"\x1b[?62;22c", b"\x1b[>1;95;0c", b"\x1b[0n", b"\x1b[?2026;2$y", b"\x1b[?1u", b"\x1b[8;50;200t",
           b"\x1b[O", b"\x1b[<35;10;5M", b"\x1b]11;rgb:1e1e/1e1e/1e1e\x1b\\", b"\x1b]10;rgb:ffff/ffff/ffff\x07",
           b"\x1bP>|kitty(0.35)\x1b\\", b"\x1b_Gi=1;OK\x1b\\", b"\x1b[12;40R\x1b[?62c"]
# what someone at a terminal sends, also with kitty's key encoding or next to a passive answer
ACTIVE = [b"x", b"\r", b"\x1b", b"\x1b[A", b"\x1b[Z", b"\x1b[3~", b"\x1b[97;5u", b"\x1b[200~hi\x1b[201~", b"\x1b[I",
          b"\x1b[<0;10;5M", b"\x1b[<64;10;5M", b"\x1b[12;40Rx"]


def load_silo(root):
    os.environ.update(XDG_RUNTIME_DIR=root, SILO_ROOT=root, XDG_STATE_HOME=root)   # never near the real sessions
    sys.dont_write_bytecode = True
    loader = importlib.machinery.SourceFileLoader("silo", str(Path(__file__).with_name("silo")))
    spec = importlib.util.spec_from_loader("silo", loader)
    sys.modules["silo"] = module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Terminal:
    """a terminal window running `silo attach`."""
    def __init__(self, session, rows, cols):
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(1, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
            session.attach()
            os._exit(0)

    def send(self, data):
        os.write(self.fd, data)

    def resize(self, rows, cols):
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def detach(self):
        self.send(b"\x1d")
        os.waitpid(self.pid, 0)
        self.pid = None
        os.close(self.fd)


class Log:
    """what the program saw: a size line for every SIGWINCH, always before the input that caused it."""
    def __init__(self, path):
        self.path, self.seen = path, 0

    def until(self, line):
        deadline = time.time() + 5
        while time.time() < deadline:
            lines = self.path.read_text().splitlines()[self.seen:] if self.path.exists() else []
            if line in lines:
                end = lines.index(line) + 1
                self.seen += end
                return lines[:end]
            time.sleep(0.01)
        raise AssertionError(f"program never saw {line!r}, only {lines}")

    def typed(self, terminal, data):
        """send input from a terminal; returns the size changes that came with it."""
        terminal.send(data)
        return [line for line in self.until(f"input {data!r}") if line.startswith("size")]

    def quiet(self, terminal):
        """no size change since the last check, with `terminal` still the active one."""
        assert self.typed(terminal, b"\x00") == []


def test_passive_input():
    silo = load_silo(tempfile.gettempdir())
    for data in PASSIVE:
        assert not silo.PASSIVE_INPUT.sub(b"", data), data
    for data in ACTIVE:
        assert silo.PASSIVE_INPUT.sub(b"", data), data


def test_latest_terminal_is_active():
    root = tempfile.mkdtemp(prefix="silo-test-")
    holder, terminals = None, []
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("session test hung")))
    signal.alarm(60)
    try:
        silo = load_silo(root)
        log = Log(Path(root) / "log")
        silo.ops.argv = lambda *_: [sys.executable, "-c", PROGRAM, str(log.path)]
        session = silo.Session(1)
        session.dir.mkdir(parents=True)
        session.update(tool=next(iter(silo.HARNESSES)), profile="p", login="l", args=[], shell=None, cwd=root, started=time.time())
        holder = os.fork()
        if holder == 0:
            try:
                session.hold()
            finally:
                os._exit(0)
        log.until("ready")
        while not session.alive():
            time.sleep(0.01)

        def attach(rows, cols):
            terminals.append(Terminal(session, rows, cols))
            log.until(f"size {rows}x{cols}")
            return terminals[-1]

        a = attach(40, 100)
        b = attach(30, 80)                                # a new terminal starts out active, smaller or not

        assert log.typed(a, b"x")[-1:] == ["size 40x100"]  # using the other one makes it active
        assert log.typed(a, b"y") == []                    # and it stays so without further redraws

        for data in PASSIVE:                               # the background terminal's answers aren't use
            assert log.typed(b, data) == [], data

        for _ in range(3):                                 # the launcher's alive() probes aren't terminals
            assert session.alive()
        time.sleep(0.1)
        log.quiet(a)

        b.resize(20, 70)                                   # a tiling WM resizes windows that aren't in use
        time.sleep(RESIZE_POLL)
        log.quiet(a)

        a.resize(45, 120)                                  # the active one is followed right away
        log.until("size 45x120")

        assert log.typed(b, b"k")[-1:] == ["size 20x70"]   # taking over at the size it got meanwhile
        assert log.typed(a, b"\x1b[I")[-1:] == ["size 45x120"]   # focusing a terminal counts, if the program asks for it

        b.resize(45, 120)                                  # same size: redraws, it may have been off until now
        time.sleep(RESIZE_POLL)
        assert log.typed(b, b"k")[-1:] == ["size 45x120"]

        a.resize(50, 130)                                  # when the active one leaves, the one before takes over
        time.sleep(RESIZE_POLL)
        log.quiet(b)
        b.detach()
        log.until("size 50x130")

        c = attach(25, 60)
        a.detach()                                         # one in the background leaving changes nothing
        log.quiet(c)

        c.detach()                                         # the session outlives its last terminal
        assert session.alive()
        attach(10, 40)
    finally:
        signal.alarm(0)
        for t in terminals:
            if t.pid:
                os.kill(t.pid, signal.SIGKILL)
                os.waitpid(t.pid, 0)
        if holder:
            os.kill(holder, signal.SIGKILL)
            os.waitpid(holder, 0)
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    test_passive_input()
    test_latest_terminal_is_active()
    print("session terminal checks passed")
