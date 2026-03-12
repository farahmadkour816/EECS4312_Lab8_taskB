import pytest

from solution import EventRegistration, UserStatus, DuplicateRequest, NotFound


def test_register_until_capacity_then_waitlist_fifo_positions():
    er = EventRegistration(capacity=2)

    s1 = er.register("u1")
    s2 = er.register("u2")
    s3 = er.register("u3")
    s4 = er.register("u4")

    assert s1 == UserStatus("registered")
    assert s2 == UserStatus("registered")
    assert s3 == UserStatus("waitlisted", 1)
    assert s4 == UserStatus("waitlisted", 2)

    snap = er.snapshot()
    assert snap["registered"] == ["u1", "u2"]
    assert snap["waitlist"] == ["u3", "u4"]


def test_cancel_registered_promotes_earliest_waitlisted_fifo():
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist
    er.register("u3")  # waitlist

    er.cancel("u1")  # should promote u2

    assert er.status("u1") == UserStatus("none")
    assert er.status("u2") == UserStatus("registered")
    assert er.status("u3") == UserStatus("waitlisted", 1)

    snap = er.snapshot()
    assert snap["registered"] == ["u2"]
    assert snap["waitlist"] == ["u3"]


def test_duplicate_register_raises_for_registered_and_waitlisted():
    er = EventRegistration(capacity=1)
    er.register("u1")
    with pytest.raises(DuplicateRequest):
        er.register("u1")

    er.register("u2")  # waitlisted
    with pytest.raises(DuplicateRequest):
        er.register("u2")


def test_waitlisted_cancel_removes_and_updates_positions():
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist pos1
    er.register("u3")  # waitlist pos2

    er.cancel("u2")    # remove from waitlist

    assert er.status("u2") == UserStatus("none")
    assert er.status("u3") == UserStatus("waitlisted", 1)

    snap = er.snapshot()
    assert snap["registered"] == ["u1"]
    assert snap["waitlist"] == ["u3"]


def test_capacity_zero_all_waitlisted_and_promotion_never_happens():
    er = EventRegistration(capacity=0)
    assert er.register("u1") == UserStatus("waitlisted", 1)
    assert er.register("u2") == UserStatus("waitlisted", 2)

    # No one can ever be registered when capacity=0
    assert er.status("u1") == UserStatus("waitlisted", 1)
    assert er.status("u2") == UserStatus("waitlisted", 2)
    assert er.snapshot()["registered"] == []

    # Cancel unknown should raise NotFound
    with pytest.raises(NotFound):
        er.cancel("missing")

def test_multiple_cancellations_promote_fifo():
    er = EventRegistration(1)

    er.register("a")
    er.register("b")
    er.register("c")

    er.cancel("a")
    assert er.status("b") == UserStatus("registered")

    er.cancel("b")
    assert er.status("c") == UserStatus("registered")


def test_reregister_after_cancel():
    er = EventRegistration(1)

    er.register("u1")
    er.cancel("u1")

    assert er.register("u1") == UserStatus("registered")

def test_cancel_unknown_user_raises_notfound():
    er = EventRegistration(capacity=1)
    with pytest.raises(NotFound):
        er.cancel("ghost")


def test_system_initialization_single_event():
    # C1: single event scope
    er = EventRegistration(capacity=2)
    assert er.snapshot()["registered"] == []
    assert er.snapshot()["waitlist"] == []


def test_register_within_capacity():
    # C2: capacity defined at init; registration works within capacity
    er = EventRegistration(capacity=2)
    assert er.register("u1") == UserStatus("registered")
    assert er.register("u2") == UserStatus("registered")
    snap = er.snapshot()
    assert snap["registered"] == ["u1", "u2"]
    assert snap["waitlist"] == []


def test_register_when_full():
    # C2: when full, users go to waitlist
    er = EventRegistration(capacity=1)
    assert er.register("u1") == UserStatus("registered")
    assert er.register("u2") == UserStatus("waitlisted", 1)
    snap = er.snapshot()
    assert snap["registered"] == ["u1"]
    assert snap["waitlist"] == ["u2"]


def test_capacity_zero_registration():
    # C3: capacity >= 0 and capacity=0 edge case behaves correctly
    er = EventRegistration(capacity=0)
    assert er.register("u1") == UserStatus("waitlisted", 1)
    assert er.register("u2") == UserStatus("waitlisted", 2)
    assert er.snapshot()["registered"] == []


def test_register_unique_user():
    # C4: each user identified by a unique user_id (basic successful registration)
    er = EventRegistration(capacity=1)
    assert er.register("uniqueA") == UserStatus("registered")
    assert er.status("uniqueA") == UserStatus("registered")


def test_duplicate_registration_prevention():
    # C4: duplicate registrations are prevented
    er = EventRegistration(capacity=1)
    er.register("dup")
    with pytest.raises(DuplicateRequest):
        er.register("dup")


def test_status_query_waitlisted_user():
    # C4: status query works for waitlisted user
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlisted
    assert er.status("u2") == UserStatus("waitlisted", 1)


def test_valid_user_id_registration():
    # C5: assumption that user_id is a valid non-empty string
    # This test validates that a normal non-empty string works.
    er = EventRegistration(capacity=1)
    assert er.register("valid_user") == UserStatus("registered")


def test_sequential_operations_consistency():
    # C6: operations are sequential; state remains consistent after each operation
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist
    er.cancel("u1")    # promotes u2
    snap = er.snapshot()
    assert snap["registered"] == ["u2"]
    assert snap["waitlist"] == []


def test_waitlist_fifo_promotion():
    # C7: FIFO promotion from waitlist
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")
    er.register("u3")
    er.cancel("u1")
    assert er.snapshot()["registered"] == ["u2"]
    assert er.snapshot()["waitlist"] == ["u3"]


def test_waitlist_cancellation():
    # C7: canceling a waitlisted user removes them and preserves order
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")
    er.register("u3")
    er.cancel("u2")
    assert er.snapshot()["registered"] == ["u1"]
    assert er.snapshot()["waitlist"] == ["u3"]


def test_capacity_not_modified_during_operations():
    # C8: capacity remains constant during execution
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")
    er.cancel("u1")

    snap = er.snapshot()
    # Works if your snapshot includes "capacity" (your current code does)
    assert snap["capacity"] == 1



############################################
############################################
###########################################
###########################################
#########LAB 9 tests start here.###########


# Covers C1, C4, AC1
def test_user_is_waitlisted_when_capacity_is_full():
    er = EventRegistration(capacity=2)

    s1 = er.register("U1")
    s2 = er.register("U2")
    s3 = er.register("U3")

    assert s1 == UserStatus("registered")
    assert s2 == UserStatus("registered")
    assert s3 == UserStatus("waitlisted", 1)

    snap = er.snapshot()
    assert snap["registered"] == ["U1", "U2"]
    assert snap["waitlist"] == ["U3"]


# Covers C2, AC2
def test_registered_cancellation_promotes_earliest_waitlisted_user():
    er = EventRegistration(capacity=2)

    er.register("U1")
    er.register("U2")
    er.register("U3")

    er.cancel("U1")

    snap = er.snapshot()
    assert snap["registered"] == ["U2", "U3"]
    assert snap["waitlist"] == []
    assert er.status("U3") == UserStatus("registered")


# Covers C5, AC3
def test_duplicate_registration_raises_duplicate_request():
    er = EventRegistration(capacity=2)

    er.register("U1")

    with pytest.raises(DuplicateRequest):
        er.register("U1")


# Covers C5, AC4
def test_cancelling_missing_user_raises_not_found():
    er = EventRegistration(capacity=2)

    er.register("U1")

    with pytest.raises(NotFound):
        er.cancel("U9")


# Covers C3, C4, AC5
def test_identical_operation_sequences_produce_identical_final_state():
    er1 = EventRegistration(capacity=2)
    er2 = EventRegistration(capacity=2)

    ops = ["U1", "U2", "U3", "U4"]
    for user in ops:
        er1.register(user)
        er2.register(user)

    er1.cancel("U1")
    er2.cancel("U1")

    er1.cancel("U4")
    er2.cancel("U4")

    assert er1.snapshot() == er2.snapshot()


# Covers C6, AC6
def test_status_returns_waitlisted_with_correct_position():
    er = EventRegistration(capacity=2)

    er.register("U1")
    er.register("U2")
    er.register("U3")
    er.register("U4")

    assert er.status("U3") == UserStatus("waitlisted", 1)
    assert er.status("U4") == UserStatus("waitlisted", 2)


# Covers C1, C4, C6, AC7
def test_waitlisted_user_cancellation_updates_positions_deterministically():
    er = EventRegistration(capacity=2)

    er.register("U1")
    er.register("U2")
    er.register("U3")
    er.register("U4")

    er.cancel("U3")

    snap = er.snapshot()
    assert snap["registered"] == ["U1", "U2"]
    assert snap["waitlist"] == ["U4"]
    assert er.status("U3") == UserStatus("none")
    assert er.status("U4") == UserStatus("waitlisted", 1)


# Covers C4, AC1, EC1
def test_capacity_zero_places_all_users_on_waitlist():
    er = EventRegistration(capacity=0)

    s1 = er.register("U1")
    s2 = er.register("U2")

    assert s1 == UserStatus("waitlisted", 1)
    assert s2 == UserStatus("waitlisted", 2)

    snap = er.snapshot()
    assert snap["registered"] == []
    assert snap["waitlist"] == ["U1", "U2"]

#################################################################################
# Add your own additional tests here to cover more cases and edge cases as needed.
#################################################################################