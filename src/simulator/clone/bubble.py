"""``SimulatorRefusal`` and ``simulator_home``, which each modified file in the Simulator's copy imports."""

from pathlib import Path


class SimulatorRefusal(RuntimeError):
    """What each refused call in the copy raises; ``str(SimulatorRefusal)`` says what it refuses."""

    def __init__(self, reason: str, *asked: object, **named: object) -> None:
        """``reason`` is the message; ``asked`` and ``named`` hold the refused call's arguments."""
        super().__init__(reason)
        self.asked = asked
        self.named = named


def simulator_home() -> Path:
    """The folder each ``Path.home()`` in the copy names, inside the Simulator's own log folder."""
    return Path.home() / ".acervator_logs" / "sim" / "clone"
