from dataclasses import dataclass
from typing import Dict, List, Optional


class DuplicateRequest(Exception):
    """Raised when a user tries to register but already exists in the system."""
    pass


class NotFound(Exception):
    """Raised when a cancellation is requested for a user not in the system."""
    pass


@dataclass(frozen=True)
class UserStatus:
    """
    Represents the current state of a user in the system.

    state:
        - "registered"
        - "waitlisted"
        - "none"
    position:
        1-based waitlist position if waitlisted; otherwise None
    """
    state: str
    position: Optional[int] = None


class EventRegistration:
    """
    Manages registration for a single event with fixed capacity.

    Deterministic behavior is required:
    - FIFO waitlist ordering
    - predictable promotion order
    - consistent state under identical operation sequences
    """

    def __init__(self, capacity: int) -> None:
        """
        Initialize the event registration system.

        Args:
            capacity: Maximum number of registered users. Must be >= 0.

        Raises:
            TypeError: If capacity is not an integer.
            ValueError: If capacity is negative.
        """
        if not isinstance(capacity, int):
            raise TypeError("capacity must be an integer")
        if capacity < 0:
            raise ValueError("capacity must be >= 0")

        self._capacity: int = capacity
        self._registered: List[str] = []
        self._waitlist: List[str] = []

    def register(self, user_id: str) -> UserStatus:
        """
        Register a user.

        Behavior:
        - If capacity is available, the user becomes registered.
        - If capacity is full, the user is added to the end of the FIFO waitlist.
        - If the user already exists in the system, raise DuplicateRequest.

        Args:
            user_id: Unique user identifier.

        Returns:
            UserStatus: "registered" or "waitlisted" with position.

        Raises:
            DuplicateRequest: If the user is already registered or waitlisted.
            TypeError: If user_id is not a string.
            ValueError: If user_id is empty or whitespace.
        """
        self._validate_user_id(user_id)

        if user_id in self._registered or user_id in self._waitlist:
            raise DuplicateRequest(f"User '{user_id}' already exists in the system.")

        if len(self._registered) < self._capacity:
            self._registered.append(user_id)
            return UserStatus("registered")

        self._waitlist.append(user_id)
        return UserStatus("waitlisted", len(self._waitlist))

    def cancel(self, user_id: str) -> None:
        """
        Cancel a user's registration or waitlist entry.

        Behavior:
        - If the user is registered, remove them.
        - If capacity becomes available and the waitlist is non-empty,
          promote the earliest waitlisted user.
        - If the user is waitlisted, remove them and preserve the relative
          order of the remaining waitlisted users.
        - If the user does not exist, raise NotFound.

        Args:
            user_id: Unique user identifier.

        Raises:
            NotFound: If the user is not found in either list.
            TypeError: If user_id is not a string.
            ValueError: If user_id is empty or whitespace.
        """
        self._validate_user_id(user_id)

        if user_id in self._registered:
            self._registered.remove(user_id)

            if (
                self._capacity > 0
                and len(self._registered) < self._capacity
                and self._waitlist
            ):
                promoted = self._waitlist.pop(0)
                self._registered.append(promoted)
            return

        if user_id in self._waitlist:
            self._waitlist.remove(user_id)
            return

        raise NotFound(f"User '{user_id}' not found for cancellation.")

    def status(self, user_id: str) -> UserStatus:
        """
        Return the current status of a user.

        Args:
            user_id: Unique user identifier.

        Returns:
            UserStatus("registered") if the user is registered.
            UserStatus("waitlisted", position) if the user is waitlisted.
            UserStatus("none") if the user is not in the system.

        Raises:
            TypeError: If user_id is not a string.
            ValueError: If user_id is empty or whitespace.
        """
        self._validate_user_id(user_id)

        if user_id in self._registered:
            return UserStatus("registered")

        if user_id in self._waitlist:
            return UserStatus("waitlisted", self._waitlist.index(user_id) + 1)

        return UserStatus("none")

    def snapshot(self) -> Dict[str, List[str]]:
        """
        Return a deterministic snapshot of the internal state.

        Returns:
            dict containing:
            - capacity
            - registered list
            - waitlist list
        """
        return {
            "capacity": self._capacity,
            "registered": list(self._registered),
            "waitlist": list(self._waitlist),
        }

    @staticmethod
    def _validate_user_id(user_id: str) -> None:
        """
        Validate the user identifier.

        Raises:
            TypeError: If user_id is not a string.
            ValueError: If user_id is empty or whitespace.
        """
        if not isinstance(user_id, str):
            raise TypeError("user_id must be a string")
        if user_id.strip() == "":
            raise ValueError("user_id must be a non-empty string")