"""Strategy abstraction relying on strict GameState/PolicyActions models."""

from __future__ import annotations

from abc import ABC, abstractmethod

from .types import FieldTeam, GameState, PolicyActions, validate_actions, validate_state


class Strategy(ABC):
    """Pure interface for mapping a GameState to PolicyActions."""

    controlled_team: FieldTeam

    def __init__(self, *, controlled_team: FieldTeam) -> None:
        if controlled_team not in ("blue", "yellow"):
            raise ValueError(f"Invalid controlled_team '{controlled_team}'")
        self.controlled_team = controlled_team

    def get_actions(self, state: GameState) -> PolicyActions:
        validated_state = validate_state(state)
        actions = self._compute_actions(validated_state)
        team_ids = (
            validated_state.team_ids("blue")
            if self.controlled_team == "blue"
            else validated_state.team_ids("yellow")
        )
        return validate_actions(actions, team=self.controlled_team, allowed_robot_ids=team_ids)

    @abstractmethod
    def _compute_actions(self, state: GameState) -> PolicyActions:
        """Implementors return commands for the controlled team."""
        raise NotImplementedError


__all__ = ["Strategy"]
