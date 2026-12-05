"""Talking to the running instance: one JSON message in, one JSON message
out, over a named pipe.

The dashboard is a SEPARATE process, and it has to be — half its job is to
start the app, which means it must exist while the app does not. So the two
need a channel, and the channel has to answer three different questions:

- is it running, and what is it doing right now (status, polled)?
- do this (pause, resume, rebind a key)?
- did that work, and if not, why (a reply, not a guess)?

singleton.py already solves half of this with named kernel objects, and a
second named EVENT per command was the first design. It was dropped because
events are fire-and-forget: they can ask for a pause and can never report
that the key name was rejected, and "read the state" would have become a
file the app writes and the dashboard polls, with all the half-written-file
races that implies. A named pipe is request/response, which is what this
actually is.

Why a pipe and not a socket on 127.0.0.1: no port to collide with, no
listening TCP socket on a machine where the only other one (server.py) is
deliberately loopback-only and token-guarded, and no port file to keep in
sync. The pipe name IS the address.

Access (2026-12-05 audit W1/N4): the pipe is made with a security
descriptor of its own — this Windows account and SYSTEM, nobody else, not
even to read — because a pipe's DEFAULT descriptor gives Everyone and
Anonymous read, and four read-only handles from another account used to
hold every listener in a ReadFile with no end. Every read and write on the
server side has a deadline (IO_TIMEOUT_S) on overlapped I/O, so a client
of our own that connects and says nothing frees its instance too. Remote
clients are refused by flag. The pipe NAME is machine-global, so what the
descriptor cannot stop is a program creating it FIRST: the app refuses to
serve beside one (FILE_FLAG_FIRST_PIPE_INSTANCE below), and the CLIENT
talks only to a pipe its own account owns, served by a process of its own
account as far as Windows will say (`_served_by_us`). It opens with
SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION, so whatever serves the
pipe may learn who the desk is and can never act as it.

Both halves are deliberately dumb. The server owns no state — it is handed
one callable and forwards to it — and the client returns None for "nothing
answered" rather than raising, because "the app is not running" is the
normal case for a dashboard that exists to start it.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from typing import Callable

import paths

PIPE_NAME = paths.kernel_name(r"\\.\pipe\DeskIT.control")
MAX_MESSAGE = 1 << 16
# pywin32 RETURNS this as ReadFile's status rather than raising it, which
# is exactly how it gets dropped on the floor.
ERROR_MORE_DATA = 234
# Connecting fails in two completely different ways, and telling them
# apart is the whole of the retry policy below.
ERROR_FILE_NOT_FOUND = 2      # there is no pipe: probably nothing running
ERROR_PIPE_BUSY = 231         # there is one, someone else is using it
ERROR_ACCESS_DENIED = 5       # CreateNamedPipe: the name is already taken
# The pipe name is machine-global, so another program — another Windows
# user's included — can create it BEFORE this app does, and then every
# command the desk sends (the recovery key typed on it among them) goes
# to that program (2026-09-23 audit A58; 2026-11-09 security-local 6).
# The first instance is therefore made with FILE_FLAG_FIRST_PIPE_INSTANCE,
# which fails when the name already exists, and the app refuses to serve
# beside it. pywin32 has the value in win32pipe on this build and not in
# win32file, so it is spelled out. Remote clients are refused outright:
# nothing on another machine has any business on this pipe.
FILE_FLAG_FIRST_PIPE_INSTANCE = 0x00080000
PIPE_REJECT_REMOTE_CLIENTS = 0x00000008
FILE_FLAG_OVERLAPPED = 0x40000000
# The client's CreateFile flags: the server may IDENTIFY the desk (read
# its token) and never impersonate it. Without SECURITY_SQOS_PRESENT a
# client opens at SecurityImpersonation, and whatever serves the pipe can
# act as the desk's user. win32file has neither constant on this build.
SECURITY_SQOS_PRESENT = 0x00100000
SECURITY_IDENTIFICATION = 0x00010000        # SecurityIdentification << 16
CLIENT_FLAGS = SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TOKEN_QUERY = 0x0008
ERROR_IO_PENDING = 997
ERROR_PIPE_CONNECTED = 535
WAIT_OBJECT_0 = 0
#: How long the server waits for a client to say its command, for the
#: client to take the answer, and for it to hang up afterwards. A client
#: writes the moment it is connected, so this is only ever reached by one
#: that is stuck — which used to hold its listener for ever.
IO_TIMEOUT_S = 5.0
#: How long the CLIENT waits for the answer once its command is in (or
#: the caller's own timeout, when that is longer). Handlers never block,
#: so this is only ever reached by a server that took the command and
#: went silent.
ANSWER_S = 30.0

log = logging.getLogger("app")
#: This process's Windows account, as a SID string (`_own_sid`). A string,
#: not a handle: nothing module-level here holds a Windows object.
_OWN_SID: list[str] = []
#: The client says once per process that it refused a foreign server: the
#: desk polls several times a second.
_REFUSED_SAID: list[bool] = []


def _pipe_modules():
    """pywin32 bits, imported lazily so importing this module is safe
    anywhere (tests import it on its own, and main.py imports it before it
    knows whether the rest of the environment is sane)."""
    import win32file
    import win32pipe
    return win32pipe, win32file


def _own_sid() -> str:
    """The SID of the account this process runs as. The pipe is made for
    it alone, and a server is believed only when it runs as it too."""
    if not _OWN_SID:
        import win32api
        import win32security
        token = win32security.OpenProcessToken(win32api.GetCurrentProcess(),
                                               TOKEN_QUERY)
        try:
            sid = win32security.GetTokenInformation(token, win32security.TokenUser)[0]
            _OWN_SID.append(win32security.ConvertSidToStringSid(sid))
        finally:
            token.Close()
    return _OWN_SID[0]


def _private_sa():
    """SECURITY_ATTRIBUTES for an instance: this account as the owner
    (an elevated copy would otherwise give the pipe to Administrators),
    full access for it and SYSTEM, protected from inheritance, and no entry
    for anybody else (the default gave Everyone and Anonymous read)."""
    import pywintypes
    import win32security
    sid = _own_sid()
    sddl = f"O:{sid}D:P(A;;GA;;;{sid})(A;;GA;;;SY)"
    sa = pywintypes.SECURITY_ATTRIBUTES()
    sa.SECURITY_DESCRIPTOR = \
        win32security.ConvertStringSecurityDescriptorToSecurityDescriptor(
            sddl, win32security.SDDL_REVISION_1)
    sa.bInheritHandle = False
    return sa


def _instance(win32pipe, *, first: bool):
    """One pipe instance, overlapped, for this account alone. `first` adds
    FILE_FLAG_FIRST_PIPE_INSTANCE, so it fails (ERROR_ACCESS_DENIED) when
    the name already exists."""
    return win32pipe.CreateNamedPipe(
        PIPE_NAME,
        win32pipe.PIPE_ACCESS_DUPLEX | FILE_FLAG_OVERLAPPED
        | (FILE_FLAG_FIRST_PIPE_INSTANCE if first else 0),
        win32pipe.PIPE_TYPE_MESSAGE
        | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT
        | PIPE_REJECT_REMOTE_CLIENTS,
        win32pipe.PIPE_UNLIMITED_INSTANCES,
        MAX_MESSAGE, MAX_MESSAGE, 0, _private_sa())


def _user_of(pid: int) -> str | None:
    """The account a process runs as, read off its token, or None when
    Windows will not say (another account's process, or a copy of ours
    running elevated, read from an unelevated desk)."""
    import win32api
    import win32security
    try:
        proc = win32api.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        try:
            token = win32security.OpenProcessToken(proc, TOKEN_QUERY)
            try:
                sid = win32security.GetTokenInformation(token, win32security.TokenUser)[0]
                return win32security.ConvertSidToStringSid(sid)
            finally:
                token.Close()
        finally:
            proc.Close()
    except Exception:                       # noqa: BLE001 — not said
        return None


def _pipe_owner(handle) -> str | None:
    """The owner the pipe's security descriptor names, or None. Ours names
    this account explicitly (`_private_sa`); an account can name only
    itself there — another's SID takes SeRestorePrivilege, which is an
    administrator's, and an administrator needs no pipe to reach us."""
    import win32security
    try:
        sd = win32security.GetSecurityInfo(handle, win32security.SE_KERNEL_OBJECT,
                                           win32security.OWNER_SECURITY_INFORMATION)
        return win32security.ConvertSidToStringSid(sd.GetSecurityDescriptorOwner())
    except Exception:                       # noqa: BLE001
        return None


def _served_by_us(win32pipe, handle) -> bool:
    """Is the end we opened served by a process of this very account?
    Asked before a byte is written: the name is machine-global, and a
    program of another account that made it first would otherwise be
    handed every command the desk sends — a typed recovery key among them
    — and answer with whatever status it liked.

    Two witnesses, and BOTH must say this account (security review
    2026-12-05, X2). The pipe's owner, always: our own server writes this
    account there (`_private_sa`), and another account can write only
    itself. And the user of the process Windows names as the server,
    whenever its token opens. The process alone was the first test, and it
    is not enough: GetNamedPipeServerProcessId keeps the id of the process
    that MADE the instance, so one that made it and left while another of
    its account held the instance open leaves an id Windows may hand to
    any new process of ours. A token that will not open (a copy of ours
    running elevated, read from an unelevated desk, or any other account's
    process) leaves the owner alone to decide, as before.

    A copy of 1.0.10 or older made its pipe with the DEFAULT descriptor,
    whose owner is the token's default owner: the user itself for a
    process that is not elevated (measured 2026-12-06 on this PC, a
    Medium-integrity process: the pipe named the user's own SID), so a
    desk of this version still talks to it. An elevated old copy names
    Administrators there and is refused, which an unelevated desk already
    did."""
    try:
        pid = int(win32pipe.GetNamedPipeServerProcessId(handle))
    except Exception:                       # noqa: BLE001
        return False
    try:
        mine = _own_sid()
    except Exception:                       # noqa: BLE001
        return False
    if pid <= 0:
        return False
    if _pipe_owner(handle) != mine:
        return False
    user = _user_of(pid)
    return user is None or user == mine


class ControlServer:
    """A small pool of pipe instances, one listener thread each.

    A pool rather than a single instance because a single one is only ever
    listening BETWEEN clients: while it serves the status poll, a button
    press arriving at that moment finds the pipe busy, and in the sliver
    where it has disconnected but not yet re-created the instance the pipe
    does not exist at all. Both look like "nothing is running" to a client
    that does not retry hard. Measured on a single instance under three
    concurrent callers, 8 of 75 commands were lost; with the pool, none.

    Handlers run ON A LISTENER THREAD, not the caller's, and they touch
    live app state — so they must be short and take whatever lock they
    need. None of them may block: a handler that waited on a transcription
    would hang the dashboard's next status poll and make a working app look
    frozen.
    """

    #: Four used to be the pool, and four handles that connected and never
    #: wrote held all of it for good (W1). The deadline frees a stuck one
    #: in IO_TIMEOUT_S now, and the descriptor keeps other accounts out;
    #: the pool is wider so a few stuck ones of our own leave room besides.
    INSTANCES = 8
    #: How long a refused first instance is tried again before the app
    #: believes it. The pipe of a copy that is just leaving can outlive
    #: its mutex by the 0.35 s main() waits for the bye cue, and a restart
    #: that lands in that gap must not lose its channel for the session;
    #: a program that took the name on purpose is still there after this.
    FIRST_WAIT_S = 3.0

    def __init__(self, handler: Callable[[str, dict], dict]) -> None:
        self._handler = handler
        self._threads: list[threading.Thread] = []
        self._stopping = threading.Event()
        self._listening = threading.Event()
        self._warned = False
        #: A Windows event stop() sets: every wait on a pipe also waits on
        #: it, so a stop ends them all without connecting to ourselves.
        self._wake = None

    def start(self) -> bool:
        """True if the listener came up. A failure is logged and swallowed:
        the dashboard is a convenience, and dictation must not depend on
        it.

        The FIRST pipe instance is made here, before any thread, with
        FILE_FLAG_FIRST_PIPE_INSTANCE: a name that already exists is
        somebody else's pipe, and the answer is to refuse — a WARNING in
        app.log, no channel — not to serve beside it. That is also why
        the first request after a start cannot find "file not found":
        WaitNamedPipe does NOT wait for a pipe that has not been created
        yet, and this one exists before start() returns.
        """
        try:
            win32pipe, _win32file = _pipe_modules()
            import win32event
        except Exception as e:
            log.info("control channel unavailable (%s) — the dashboard will "
                     "not be able to see this instance", e)
            return False
        self._stopping.clear()
        self._wake = win32event.CreateEvent(None, True, False, None)
        deadline = time.monotonic() + max(0.0, self.FIRST_WAIT_S)
        while True:
            try:
                first = _instance(win32pipe, first=True)
                break
            except Exception as e:
                taken = getattr(e, "winerror", 0) == ERROR_ACCESS_DENIED
                if taken and time.monotonic() < deadline:
                    time.sleep(0.1)
                    continue
                if taken:
                    log.warning(
                        "control channel refused: a pipe named %s already "
                        "exists and this app did not make it — the desk "
                        "will not see or drive this instance until whatever "
                        "holds the name is gone", PIPE_NAME)
                else:
                    log.warning("control channel did not come up (%r)", e)
                self._close_wake()
                return False
        self._listening.set()
        self._threads = [
            threading.Thread(target=self._run, args=(first if i == 0 else None,),
                             daemon=True, name=f"control-{i}")
            for i in range(self.INSTANCES)]
        for thread in self._threads:
            thread.start()
        return self._listening.wait(timeout=3)

    def stop(self) -> None:
        if not self._threads:
            self._close_wake()
            return
        self._stopping.set()
        # Every wait a listener makes — for a client, for its command, for
        # it to take the answer — also waits on this event, so setting it
        # ends them all; each listener cancels its own I/O and leaves.
        try:
            import win32event
            win32event.SetEvent(self._wake)
        except Exception:                   # noqa: BLE001 — never came up
            pass
        for thread in self._threads:
            thread.join(timeout=2)
        self._threads = []
        self._close_wake()

    def _close_wake(self) -> None:
        wake, self._wake = self._wake, None
        if wake is not None:
            try:
                wake.Close()
            except Exception:               # noqa: BLE001
                pass

    # -- control thread --

    def _run(self, handle=None) -> None:
        import pywintypes
        import win32event
        win32pipe, win32file = _pipe_modules()
        overlapped = pywintypes.OVERLAPPED()
        overlapped.hEvent = win32event.CreateEvent(None, True, False, None)
        try:
            while not self._stopping.is_set():
                if handle is None:
                    try:
                        handle = _instance(win32pipe, first=False)
                    except Exception as e:
                        # Not a client hanging up: the name would not take
                        # another instance. Said once at WARNING (the first
                        # version said it at DEBUG and spun on it, four
                        # threads at full speed), then a half-second pause.
                        if not self._warned:
                            self._warned = True
                            log.warning("control channel: could not make a pipe "
                                        "instance (%r)", e)
                        self._stopping.wait(0.5)
                        continue
                try:
                    self._listening.set()
                    if not self._connect(win32pipe, win32file, handle, overlapped):
                        break                       # stopping
                    self._serve_one(win32pipe, win32file, handle, overlapped)
                except Exception as e:
                    if not self._stopping.is_set():
                        # A client that hangs up mid-message, or one that
                        # says nothing until the deadline, is routine (the
                        # instance's own failures are above, at WARNING).
                        # Log and carry on rather than killing the channel
                        # for the rest of the session.
                        log.debug("control channel hiccup: %r", e)
                finally:
                    try:
                        win32pipe.DisconnectNamedPipe(handle)
                    except Exception:
                        pass
                    try:
                        win32file.CloseHandle(handle)
                    except Exception:
                        pass
                    handle = None
        finally:
            if handle is not None:            # stopped before it was served
                try:
                    win32file.CloseHandle(handle)
                except Exception:
                    pass
            try:
                overlapped.hEvent.Close()
            except Exception:                 # noqa: BLE001
                pass

    def _wait(self, win32file, handle, overlapped, timeout_s: float | None) -> int:
        """The overlapped operation just started on `handle`, finished:
        its byte count. Raises TimeoutError when `timeout_s` passes first,
        InterruptedError on a stop — the operation cancelled either way
        before the OVERLAPPED is used again — and the operation's own
        error when it failed."""
        import win32event
        ms = win32event.INFINITE if timeout_s is None else max(1, int(timeout_s * 1000))
        which = win32event.WaitForMultipleObjects(
            [overlapped.hEvent, self._wake], False, ms)
        if which != WAIT_OBJECT_0:
            try:
                win32file.CancelIo(handle)
            except Exception:               # noqa: BLE001
                pass
            try:
                win32file.GetOverlappedResult(handle, overlapped, True)
            except Exception:               # noqa: BLE001 — aborted, as asked
                pass
            if which == WAIT_OBJECT_0 + 1:
                raise InterruptedError("the channel is stopping")
            raise TimeoutError("the client said nothing in time")
        return win32file.GetOverlappedResult(handle, overlapped, False)

    def _connect(self, win32pipe, win32file, handle, overlapped) -> bool:
        """Wait for a client. False when the channel is stopping."""
        import win32event
        win32event.ResetEvent(overlapped.hEvent)
        status = win32pipe.ConnectNamedPipe(handle, overlapped)
        if status == ERROR_PIPE_CONNECTED:         # it came before we asked
            return not self._stopping.is_set()
        try:
            self._wait(win32file, handle, overlapped, None)
        except InterruptedError:
            return False
        return not self._stopping.is_set()

    def _serve_one(self, win32pipe, win32file, handle, overlapped) -> None:
        import win32event
        buffer = win32file.AllocateReadBuffer(MAX_MESSAGE)
        win32event.ResetEvent(overlapped.hEvent)
        win32file.ReadFile(handle, buffer, overlapped)
        n = self._wait(win32file, handle, overlapped, IO_TIMEOUT_S)
        data = bytes(buffer[:n])
        try:
            request = json.loads(data.decode("utf-8"))
            command = str(request.get("command", ""))
            args = request.get("args") or {}
            reply = self._handler(command, args)
        except Exception as e:
            # Never let a bad request take the channel down — answer with
            # the failure so the dashboard can SAY what went wrong.
            reply = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        payload = json.dumps(reply, ensure_ascii=False).encode("utf-8")
        win32event.ResetEvent(overlapped.hEvent)
        win32file.WriteFile(handle, payload, overlapped)
        self._wait(win32file, handle, overlapped, IO_TIMEOUT_S)
        # The answer is in the pipe, not yet in the client: a disconnect now
        # would throw away what it has not read. FlushFileBuffers waited for
        # that with no end; this waits for the client to hang up — which it
        # does the moment it has read — within the same deadline.
        win32event.ResetEvent(overlapped.hEvent)
        try:
            win32file.ReadFile(handle, buffer, overlapped)
            self._wait(win32file, handle, overlapped, IO_TIMEOUT_S)
        except Exception:                   # noqa: BLE001 — hung up: done
            pass


def send(command: str, timeout_ms: int = 2000, **args) -> dict | None:
    """Ask the running instance something. None = nothing is listening.

    None and {"ok": False} are different answers on purpose: "the app is
    not running" and "the app refused" want different words in front of the
    user, and collapsing them is how a rejected key name comes out as "the
    app is not running" and sends someone restarting it.
    """
    try:
        win32pipe, win32file = _pipe_modules()
    except Exception:
        return None
    # Two different races live here, and they need opposite policies —
    # which is why CreateFile is inside the loop and why the error code
    # matters:
    #
    # - "no pipe at all" (ERROR_FILE_NOT_FOUND). Usually true: nothing is
    #   running, and the dashboard polls this several times a second, so it
    #   has to fail FAST. But it is also the microsecond sliver between the
    #   server closing one instance and creating the next, so it gets a few
    #   quick retries before being believed.
    # - "busy" (ERROR_PIPE_BUSY, or WaitNamedPipe timing out). Something IS
    #   listening, another client just got there first. WaitNamedPipe
    #   succeeding does not RESERVE the instance — it only says one was
    #   free a moment ago — so the loser must keep trying until the
    #   caller's own timeout. The dashboard always has two clients (the
    #   status poller every 800 ms, plus a thread per button press), and a
    #   dropped "pause" is not cosmetic: it leaves the hook live while the
    #   key-capture window is open, so the key being rebound fires for real.
    #
    # Retrying is safe: nothing has been written yet, so no command can be
    # executed twice.
    deadline = time.monotonic() + max(0.05, timeout_ms / 1000)
    handle = None
    missing = 0
    while handle is None:
        try:
            win32pipe.WaitNamedPipe(PIPE_NAME, 50)
            handle = win32file.CreateFile(
                PIPE_NAME, win32file.GENERIC_READ | win32file.GENERIC_WRITE,
                0, None, win32file.OPEN_EXISTING,
                CLIENT_FLAGS | FILE_FLAG_OVERLAPPED, None)
        except Exception as e:
            if getattr(e, "winerror", 0) == ERROR_FILE_NOT_FOUND:
                missing += 1
                if missing >= 3:
                    return None       # genuinely nothing listening
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.02)
    # Before a byte goes in: is this end served by our own account? A pipe
    # of the same name made by another account's program is "nothing
    # answered" to every caller, and said once in the log.
    if not _served_by_us(win32pipe, handle):
        try:
            win32file.CloseHandle(handle)
        except Exception:
            pass
        if not _REFUSED_SAID:
            _REFUSED_SAID.append(True)
            log.warning("control channel: %s is served by a program of another "
                        "Windows account — nothing was sent to it", PIPE_NAME)
        return None
    overlapped = None
    try:
        import pywintypes
        import win32event
        win32pipe.SetNamedPipeHandleState(
            handle, win32pipe.PIPE_READMODE_MESSAGE, None, None)
        payload = json.dumps({"command": command, "args": args},
                             ensure_ascii=False).encode("utf-8")
        # The write and the read have an end too (ANSWER_S): a server that
        # takes the command and never answers used to hold the desk's
        # thread for good.
        overlapped = pywintypes.OVERLAPPED()
        overlapped.hEvent = win32event.CreateEvent(None, True, False, None)
        answer_by = time.monotonic() + max(ANSWER_S, timeout_ms / 1000)
        win32file.WriteFile(handle, payload, overlapped)
        _client_wait(win32file, handle, overlapped, answer_by)
        # A reply longer than the buffer comes as ERROR_MORE_DATA with the
        # buffer FULL, then the rest. Dropping it truncated a long reply
        # into invalid JSON, and the except below then reported a perfectly
        # healthy app as "nothing is listening".
        chunks: list[bytes] = []
        buffer = win32file.AllocateReadBuffer(MAX_MESSAGE)
        while True:
            win32event.ResetEvent(overlapped.hEvent)
            try:
                win32file.ReadFile(handle, buffer, overlapped)
                n = _client_wait(win32file, handle, overlapped, answer_by)
            except pywintypes.error as e:
                if e.winerror != ERROR_MORE_DATA:
                    raise
                chunks.append(bytes(buffer))
                continue
            chunks.append(bytes(buffer[:n]))
            break
        return json.loads(b"".join(chunks).decode("utf-8"))
    except Exception:
        return None
    finally:
        if handle is not None:
            try:
                win32file.CloseHandle(handle)
            except Exception:
                pass
        if overlapped is not None:
            try:
                overlapped.hEvent.Close()
            except Exception:
                pass


def _client_wait(win32file, handle, overlapped, by: float) -> int:
    """The client's overlapped operation, finished by the monotonic time
    `by`: its byte count, or TimeoutError with the operation cancelled.
    ERROR_MORE_DATA comes out as pywin32's error, for the caller."""
    import win32event
    ms = max(1, int((by - time.monotonic()) * 1000))
    if win32event.WaitForSingleObject(overlapped.hEvent, ms) != WAIT_OBJECT_0:
        try:
            win32file.CancelIo(handle)
        except Exception:                   # noqa: BLE001
            pass
        try:
            win32file.GetOverlappedResult(handle, overlapped, True)
        except Exception:                   # noqa: BLE001 — aborted, as asked
            pass
        raise TimeoutError("the app did not answer in time")
    return win32file.GetOverlappedResult(handle, overlapped, False)
