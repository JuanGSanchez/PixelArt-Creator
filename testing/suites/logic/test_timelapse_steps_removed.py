"""Tests for the frames that stay after the oldest undo steps are removed.

REQ-P9-LOGIC-017, REQ-P9-LOGIC-022. When the first ``count`` steps of the undo
history are removed, the recording keeps only the frames whose identity is
among the survivors. Those frames move down by ``count`` positions, are
numbered again from 0, and keep their identity and their snapshot.

The function is called positionally, as
``drop_removed_steps(session, surviving_ids, count)``, and is looked up on the
module at call time, so that each test reports on its own.

No Qt import.
"""

from __future__ import annotations

from typing import FrozenSet, Iterable

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pixelart_creator.logic import timelapse
from pixelart_creator.logic.timelapse import (
    TIMELAPSE_IDENTITY_SCHEMA_VERSION,
    TimelapseError,
    TimelapseFrame,
    TimelapseSession,
    drop_discarded,
)

_RECORDING_ID = "steps-removed-recording"

# Seven recorded steps and one more for the step that causes the removal: eight
# frames at history positions 1 to 8, of which the first five steps are removed.
_RECORDED_POSITIONS = tuple(range(1, 9))
_REMOVED_STEPS = 5


def _frame_id(ordinal: int) -> str:
    return f"{_RECORDING_ID}:{ordinal}"


def _session(positions: Iterable[int]) -> TimelapseSession:
    """Return an identity-bearing session with one frame per history position."""
    return TimelapseSession(
        schema_version=TIMELAPSE_IDENTITY_SCHEMA_VERSION,
        frames=tuple(
            TimelapseFrame(
                index=index,
                command_id=position,
                snapshot_id=f"snapshot-{position}",
                frame_id=_frame_id(position),
            )
            for index, position in enumerate(positions)
        ),
        recording_id=_RECORDING_ID,
    )


def _ids(positions: Iterable[int]) -> FrozenSet[str]:
    return frozenset(_frame_id(position) for position in positions)


def _drop_removed_steps(session, surviving_ids, count):
    return timelapse.drop_removed_steps(session, surviving_ids, count)


class TestFramesThatStay:
    def test_frames_that_are_not_among_the_survivors_leave(self):
        session = _session(_RECORDED_POSITIONS)

        result = _drop_removed_steps(session, _ids((5, 6, 7, 8)), _REMOVED_STEPS)

        assert [frame.frame_id for frame in result.frames] == [
            _frame_id(5),
            _frame_id(6),
            _frame_id(7),
            _frame_id(8),
        ]

    def test_identity_decides_which_frame_leaves_not_its_position(self):
        session = _session(_RECORDED_POSITIONS)

        # Position 7 is far enough up to stay, but its identity is not a
        # survivor (its step had been undone and replaced).
        result = _drop_removed_steps(session, _ids((5, 6, 8)), _REMOVED_STEPS)

        assert [frame.frame_id for frame in result.frames] == [
            _frame_id(5),
            _frame_id(6),
            _frame_id(8),
        ]
        assert [frame.index for frame in result.frames] == [0, 1, 2]
        assert [frame.command_id for frame in result.frames] == [0, 1, 3]

    def test_survivors_keep_their_identity_and_snapshot(self):
        session = _session(_RECORDED_POSITIONS)

        result = _drop_removed_steps(session, _ids((5, 6, 7, 8)), _REMOVED_STEPS)

        assert [(f.frame_id, f.snapshot_id) for f in result.frames] == [
            (f.frame_id, f.snapshot_id) for f in session.frames[4:]
        ]

    def test_survivors_are_numbered_again_from_zero(self):
        session = _session(_RECORDED_POSITIONS)

        result = _drop_removed_steps(session, _ids((5, 6, 7, 8)), _REMOVED_STEPS)

        assert [frame.index for frame in result.frames] == [0, 1, 2, 3]

    def test_survivors_move_down_by_the_number_of_removed_steps(self):
        session = _session(_RECORDED_POSITIONS)

        result = _drop_removed_steps(session, _ids((5, 6, 7, 8)), _REMOVED_STEPS)

        assert [frame.command_id for frame in result.frames] == [0, 1, 2, 3]

    def test_the_session_keeps_its_schema_version_and_recording_id(self):
        session = _session(_RECORDED_POSITIONS)

        result = _drop_removed_steps(session, _ids((5, 6, 7, 8)), _REMOVED_STEPS)

        assert result.schema_version == session.schema_version
        assert result.recording_id == session.recording_id

    def test_a_survivor_may_land_on_position_zero(self):
        session = _session((3,))

        result = _drop_removed_steps(session, _ids((3,)), 3)

        assert [(f.index, f.command_id, f.frame_id) for f in result.frames] == [
            (0, 0, _frame_id(3))
        ]

    def test_no_survivor_leaves_an_empty_session(self):
        session = _session((1, 2))

        result = _drop_removed_steps(session, frozenset(), 2)

        assert result.frames == ()

    def test_the_given_session_is_not_changed(self):
        session = _session(_RECORDED_POSITIONS)

        result = _drop_removed_steps(session, _ids((5, 6, 7, 8)), _REMOVED_STEPS)

        assert result is not session
        assert session == _session(_RECORDED_POSITIONS)

    def test_a_count_of_zero_changes_nothing(self):
        session = _session(_RECORDED_POSITIONS)

        result = _drop_removed_steps(session, _ids(_RECORDED_POSITIONS), 0)

        assert result == session


class TestRefusals:
    def test_a_survivor_below_the_count_is_an_error(self):
        session = _session(_RECORDED_POSITIONS)

        # Position 4 would move to -1.
        with pytest.raises(TimelapseError):
            _drop_removed_steps(session, _ids((4, 5, 6, 7, 8)), _REMOVED_STEPS)

        assert session == _session(_RECORDED_POSITIONS)

    @pytest.mark.parametrize("count", [-1, -5])
    def test_a_negative_count_is_an_error(self, count):
        session = _session(_RECORDED_POSITIONS)

        with pytest.raises(TimelapseError):
            _drop_removed_steps(session, _ids(_RECORDED_POSITIONS), count)

    @pytest.mark.parametrize("count", [1.5, 1.0, "1", None, True])
    def test_a_count_that_is_not_a_whole_number_is_an_error(self, count):
        session = _session(_RECORDED_POSITIONS)

        with pytest.raises(TimelapseError):
            _drop_removed_steps(session, _ids((5, 6, 7, 8)), count)


@given(
    positions=st.lists(
        st.integers(min_value=0, max_value=200), unique=True, max_size=30
    ).map(sorted),
    count=st.integers(min_value=0, max_value=200),
)
def test_every_reachable_frame_stays_in_order_and_moves_down_by_the_count(
    positions, count
):
    session = _session(positions)
    reachable = [position for position in positions if position >= count]

    result = _drop_removed_steps(session, _ids(reachable), count)

    assert [frame.frame_id for frame in result.frames] == [
        _frame_id(position) for position in reachable
    ]
    assert [frame.command_id for frame in result.frames] == [
        position - count for position in reachable
    ]
    assert [frame.index for frame in result.frames] == list(range(len(reachable)))


def test_dropping_a_discarded_branch_still_leaves_positions_as_they_are():
    session = _session(_RECORDED_POSITIONS)

    result = drop_discarded(session, _ids((5, 6, 7, 8)))

    assert [frame.command_id for frame in result.frames] == [5, 6, 7, 8]
    assert [frame.index for frame in result.frames] == [0, 1, 2, 3]
