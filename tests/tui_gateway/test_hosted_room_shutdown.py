"""Shutdown contract for a hosted room with an active session turn."""

import time

import pytest

from gateway import hosted_room_driver as state
from gateway import hosted_rooms
from persistence_assembly import open_persistence, profile_scope
from tests.tui_gateway.test_hosted_room_driver_runtime import (
    BINDING,
    FakeSessionRPC,
    PROFILE,
    ROOM_ID,
    _admit,
    _identity,
    _runtime,
)


@pytest.fixture
def store(tmp_path):
    handle = open_persistence(profile_scope(home=tmp_path))
    try:
        hosted_rooms.create_room(
            handle, placement="profile", room_id=ROOM_ID, name="Release room",
            members=[{"profile": PROFILE, "handle": PROFILE}],
            authority_gateway_id=BINDING.gateway_id, now=time.time(),
        )
        yield handle
    finally:
        handle.close()


def test_stop_is_bounded_and_does_not_interrupt_active_turn(store):
    identity = _identity()
    _admit(store, identity)
    rpc = FakeSessionRPC(auto_complete=False)
    runtime = _runtime(store, rpc, poll_interval_seconds=0.01)

    runtime.start()
    assert rpc.submitted.wait(30.0)
    started = time.monotonic()
    stopped = runtime.stop(timeout=5.0)

    assert stopped is True
    # Bounded without waiting for the active turn (which never completes).
    assert time.monotonic() - started < 2.0
    assert state.get_task(store, identity, placement="profile")["status"] == "running"
    assert not [call for call in rpc.calls if call[0] == "interrupt"]
