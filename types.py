"""Typed game-state and action models for ROS connector strategies."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import IntEnum
from types import MappingProxyType
from typing import Literal, Mapping, Sequence

FieldTeam = Literal["blue", "yellow"]



def _ensure_finite(name: str, value: float) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite float; got {value!r}")


class RobotId(IntEnum):
    """Canonical identifiers for SSL-EL robots (supports standard 3-per-side)."""

    ROBOT_0 = 0
    ROBOT_1 = 1
    ROBOT_2 = 2


@dataclass(frozen=True)
class RobotPose:
    """Pose on the SSL field in meters and radians."""

    x: float
    y: float
    theta_rad: float

    def __post_init__(self) -> None:
        _ensure_finite("RobotPose.x", self.x)
        _ensure_finite("RobotPose.y", self.y)
        _ensure_finite("RobotPose.theta_rad", self.theta_rad)


@dataclass(frozen=True)
class BallState:
    """Ball position plus optional planar velocity components."""

    x: float
    y: float
    vx: float | None = None
    vy: float | None = None

    def __post_init__(self) -> None:
        _ensure_finite("BallState.x", self.x)
        _ensure_finite("BallState.y", self.y)
        if self.vx is not None:
            _ensure_finite("BallState.vx", self.vx)
        if self.vy is not None:
            _ensure_finite("BallState.vy", self.vy)


@dataclass(frozen=True)
class TeamState:
    """Ordered set of robot poses for one team."""

    robots: Mapping[int, RobotPose] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.robots, Mapping):
            raise TypeError("TeamState.robots must be a mapping")
        seen_ids: set[int] = set()
        sorted_items = []
        for robot_id, pose in sorted(self.robots.items(), key=lambda item: item[0]):
            if not isinstance(robot_id, int) or robot_id < 0:
                raise ValueError("TeamState robot IDs must be non-negative integers")
            if robot_id in seen_ids:
                raise ValueError(f"Duplicate robot ID detected: {robot_id}")
            seen_ids.add(robot_id)
            if not isinstance(pose, RobotPose):
                raise TypeError("TeamState values must be RobotPose instances")
            sorted_items.append((robot_id, pose))
        object.__setattr__(self, "robots", MappingProxyType(dict(sorted_items)))

    @property
    def robot_ids(self) -> tuple[int, ...]:
        return tuple(self.robots.keys())


@dataclass(frozen=True)
class GameState:
    """Full snapshot of both teams and the ball."""

    step: int
    blue: TeamState
    yellow: TeamState
    ball: BallState
    timestamp: float | None = None

    def __post_init__(self) -> None:
        if self.step < 0:
            raise ValueError("GameState.step must be non-negative")
        if self.timestamp is not None:
            _ensure_finite("GameState.timestamp", self.timestamp)
            if self.timestamp < 0:
                raise ValueError("GameState.timestamp must be non-negative")

    def team_ids(self, team: FieldTeam) -> tuple[int, ...]:
        return self.blue.robot_ids if team == "blue" else self.yellow.robot_ids


@dataclass(frozen=True)
class ActionCommand:
    """Robot command values expected by downstream ROS publishers."""

    drive_x: float
    drive_y: float
    turn: float
    kick_x: float
    kick_z: float = 0.0

    def __post_init__(self) -> None:
        for name, value in (
            ("drive_x", self.drive_x),
            ("drive_y", self.drive_y),
            ("turn", self.turn),
            ("kick_x", self.kick_x),
            ("kick_z", self.kick_z),
        ):
            _ensure_finite(f"ActionCommand.{name}", value)


@dataclass(frozen=True)
class PolicyActions:
    """Action dictionary for the controlled team."""

    team: FieldTeam
    commands: Mapping[int, ActionCommand]

    def __post_init__(self) -> None:
        if self.team not in ("blue", "yellow"):
            raise ValueError(f"Unknown team '{self.team}'")
        if not isinstance(self.commands, Mapping):
            raise ValueError("PolicyActions.commands must be a mapping")
        seen_ids: set[int] = set()
        sorted_items = []
        for robot_id, command in sorted(self.commands.items(), key=lambda item: item[0]):
            if not isinstance(robot_id, int) or robot_id < 0:
                raise ValueError("PolicyActions robot IDs must be non-negative integers")
            if robot_id in seen_ids:
                raise ValueError(f"Duplicate robot ID detected: {robot_id}")
            seen_ids.add(robot_id)
            if not isinstance(command, ActionCommand):
                raise TypeError("PolicyActions values must be ActionCommand instances")
            sorted_items.append((robot_id, command))
        object.__setattr__(self, "commands", MappingProxyType(dict(sorted_items)))

    @property
    def robot_ids(self) -> tuple[int, ...]:
        return tuple(self.commands.keys())


def validate_state(state: GameState) -> GameState:
    """Return state if valid, otherwise raise ValueError."""

    if not isinstance(state, GameState):
        raise TypeError("validate_state expects a GameState instance")
    if not isinstance(state.blue, TeamState) or not isinstance(state.yellow, TeamState):
        raise TypeError("GameState teams must be TeamState instances")
    if not isinstance(state.ball, BallState):
        raise TypeError("GameState.ball must be a BallState instance")
    return state


def validate_actions(
    actions: PolicyActions,
    *,
    team: FieldTeam,
    allowed_robot_ids: Sequence[int] | None = None,
) -> PolicyActions:
    """Return actions if valid, otherwise raise ValueError."""

    if not isinstance(actions, PolicyActions):
        raise TypeError("validate_actions expects a PolicyActions instance")

    if actions.team != team:
        raise ValueError(
            f"PolicyActions.team mismatch: expected '{team}', got '{actions.team}'"
        )

    if allowed_robot_ids is not None:
        expected = tuple(int(robot_id) for robot_id in allowed_robot_ids)
        if any(robot_id < 0 for robot_id in expected):
            raise ValueError("allowed_robot_ids must contain non-negative integers")
        normalized_expected = tuple(sorted(set(expected)))
        if len(normalized_expected) != len(expected):
            raise ValueError("allowed_robot_ids must not contain duplicate IDs")
        actual = actions.robot_ids
        if normalized_expected != actual:
            raise ValueError(
                "PolicyActions robot IDs must match expected set; "
                f"expected {expected}, got {actual}"
            )

    return actions


__all__ = [
    "FieldTeam",
    "RobotId",
    "RobotPose",
    "BallState",
    "TeamState",
    "GameState",
    "ActionCommand",
    "PolicyActions",
    "validate_state",
    "validate_actions",
]
